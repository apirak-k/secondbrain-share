"""Local preflight and recovery for both setup entry points."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone

REPO = Path(__file__).resolve().parents[2]
MARKER = "<!-- secondbrain:personal-rules -->"
SHARED_SKILLS = "~/.agents/skills"
LEGACY_CLAUDE_SKILLS = "~/.claude/skills"


def targets(home, claude=None, codex=None, agy=None):
    claude = claude or home / ".claude"
    codex = codex or home / ".codex"
    agy = agy or home / ".gemini"
    return {
        "CLAUDE.md": claude / "CLAUDE.md",
        "settings.json": claude / "settings.json",
        "codex.md": codex / "AGENTS.md",
        "config.toml": codex / "config.toml",
        "agy.md": agy / "AGENTS.md",
        "skills.json": agy / "config" / "skills.json",
    }


def pointers():
    path = (REPO / "personal-rules.md").as_posix()
    return {
        "CLAUDE.md": "@" + path,
        "codex.md": f"{MARKER}\nBefore anything else, read {path} and follow every rule in it, as well as AGENTS.md in the repo root when working in a repo. You are allowed to read files outside the workspace.",
        "agy.md": f"{MARKER}\n@[personal rules]({path})\n@[agy rules]({(REPO / 'install/agy/rules.md').as_posix()})",
    }


def atomic_write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temp = Path(stream.name)
        try:
            stream.write(data)
            stream.close()
            os.replace(temp, path)
        finally:
            if temp.exists():
                temp.unlink()


def rules_link(path):
    return path.is_symlink() and Path(os.readlink(path)).name == "personal-rules.md"


def atomic_symlink(path, target):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temp = Path(stream.name)
    temp.unlink()
    try:
        os.symlink(target, temp)
        os.replace(temp, path)
    finally:
        if temp.is_symlink() or temp.exists():
            temp.unlink()


def read_file(path, allow_rules_link=False):
    if path.parent.is_symlink() or getattr(path.parent, "is_junction", lambda: False)():
        raise ValueError(f"Refusing linked file {path}")
    if allow_rules_link and rules_link(path):
        return update_rules(None, "codex.md")
    if path.is_symlink():
        raise ValueError(f"Refusing linked file {path}")
    try:
        return path.read_bytes()
    except FileNotFoundError:
        return None


def opencode_rules(home, remove=False, copy=False):
    def marked(data):
        return f"<!-- secondbrain:opencode {hashlib.sha256(data).hexdigest()} -->\n".encode() + data

    path = home / ".config/opencode/AGENTS.md"
    source = REPO / "personal-rules.md"
    if path.is_symlink() and Path(os.readlink(path)) == source and not path.parent.is_symlink():
        if remove:
            path.unlink()
        return
    current = read_file(path)
    if current is not None:
        if not copy or current != marked(current.partition(b"\n")[2]):
            print(f"Keeping unmanaged or edited file: {path}")
            return
    if remove:
        if current is not None:
            path.unlink()
    elif copy:
        atomic_write(path, marked(source.read_bytes()))
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.symlink_to(source)


def backup(root, files):
    if root.is_symlink() or REPO in root.resolve().parents or root.resolve() == REPO:
        raise ValueError("Use a private backup directory outside the repo")
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    prefix = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ-")
    folder = Path(tempfile.mkdtemp(prefix=prefix, dir=root))
    manifest = {}
    for name, path in files.items():
        data = read_file(path, name == "codex.md")
        manifest[name] = None
        if data is not None:
            atomic_write(folder / name, data)
            if read_file(folder / name) != data:
                raise ValueError(f"Backup verification failed for {name}")
            manifest[name] = hashlib.sha256(data).hexdigest()
    atomic_write(folder / "manifest.json", json.dumps(manifest).encode())
    print("Settings backup:", folder.name)
    return folder.name


def restore(root, files, snap, apply):
    if not re.fullmatch(r"[0-9]{8}T[0-9]{6}Z-[a-z0-9_]+", snap):
        raise ValueError("Expected a backup ID")
    folder = root / snap
    if root.is_symlink() or folder.is_symlink() or folder.resolve().parent != root.resolve():
        raise ValueError("Invalid backup location")
    manifest = json.loads(read_file(folder / "manifest.json") or b"{}")
    if not isinstance(manifest, dict) or manifest.keys() != files.keys():
        raise ValueError("Incomplete backup manifest")
    changes = {}
    previous = {}
    for name, path in files.items():
        data = read_file(folder / name)
        digest = None if data is None else hashlib.sha256(data).hexdigest()
        if digest != manifest[name]:
            raise ValueError(f"Invalid backup for {name}")
        if data is None:
            print("Absent at backup, leave unchanged:", path)
        elif data != (current := read_file(path, name == "codex.md")):
            previous[path] = current
            print("Replace:", path)
            changes[path] = data
    if not changes:
        print("No changes.")
    elif not apply:
        print("Preview only. Repeat with --apply (PowerShell: -Apply) to restore.")
    else:
        undo = backup(root, files)
        print("Pre-restore backup:", undo)
        codex_path = files["codex.md"]
        written = []
        try:
            for path, data in changes.items():
                if read_file(path, path == codex_path) != previous[path]:
                    raise ValueError(f"Changed during restore: {path}")
                atomic_write(path, data)
                written.append(path)
        except (OSError, ValueError):
            for path in reversed(written):
                try:
                    if read_file(path, path == codex_path) != changes[path]:
                        raise ValueError("File changed during rollback")
                    if previous[path] is None:
                        path.unlink()
                    else:
                        atomic_write(path, previous[path])
                except (OSError, ValueError):
                    print(f"Manual recovery needed for {path}. Check {undo}.", file=sys.stderr)
            raise
        print("Restored settings.")
        return undo


def config(path):
    raw = read_file(path)
    data = {} if raw is None else json.loads(raw.decode("utf-8-sig"))
    if not isinstance(data, dict) or not isinstance(data.setdefault("entries", []), list):
        raise ValueError("Invalid skills.json structure")
    for entry in data["entries"]:
        if not isinstance(entry, dict) or not isinstance(entry.get("path"), str):
            raise ValueError("Invalid skills.json entry")
    return data


END = "<!-- /secondbrain:personal-rules -->"
VENDORS = {"claude": "CLAUDE.md", "codex": "codex.md", "agy": "agy.md"}
CLIENT_INSTALLERS = {
    "claude": {
        "mac": "curl -fsSL https://claude.ai/install.sh | bash",
        "win": "irm https://claude.ai/install.ps1 | iex",
    },
    "codex": {
        "mac": "npm install -g @openai/codex",
        "win": "npm install -g @openai/codex",
    },
    "agy": {
        "mac": "curl -fsSL https://antigravity.google/cli/install.sh | bash",
        "win": "irm https://antigravity.google/cli/install.ps1 | iex",
    },
}
SETUP_LISTS = ("shared", "claude", "codex", "agy")


def parse_clients(raw):
    if raw is None:
        return []
    parts = [part.strip().lower() for part in raw.split(",")]
    if not parts or any(not part for part in parts):
        raise ValueError(f"Invalid client list (valid: {', '.join(VENDORS)})")
    unknown = [part for part in parts if part not in VENDORS]
    if unknown:
        raise ValueError(f"Unknown client(s): {', '.join(unknown)} (valid: {', '.join(VENDORS)})")
    return list(dict.fromkeys(parts))


def install_clients(raw, preview=False):
    clients = parse_clients(raw)
    platform = "win" if os.name == "nt" else "mac"
    for client in clients:
        if shutil.which(client):
            print(f"[dry-run] skip already installed CLI: {client}" if preview else f"Skip already installed CLI: {client}")
            continue
        cmd = CLIENT_INSTALLERS[client][platform]
        if preview:
            print(f"[dry-run] install-client-{client} : {cmd}")
            continue
        if client == "codex" and not (shutil.which("node") and shutil.which("npm")):
            raise ValueError("Codex installation requires Node.js and npm on PATH")
        print(f"== install-client-{client}")
        if os.name == "nt":
            ps_cmd = cmd.replace("'", "''")
            script = (
                f"$global:LASTEXITCODE = 0; Invoke-Expression '{ps_cmd}' -ErrorAction Stop; "
                "if ($LASTEXITCODE) { exit $LASTEXITCODE }"
            )
            argv = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script]
        else:
            argv = ["bash", "-o", "pipefail", "-c", cmd]
        result = subprocess.run(argv, stdin=subprocess.DEVNULL)
        if result.returncode != 0:
            raise ValueError(f"Client install failed for {client} ({result.returncode})")
    return clients


def update_rules(raw, name, remove=False):
    """Replace only our block or the exact legacy import produced by setup."""
    raw = raw or b""
    bom = b"\xef\xbb\xbf" if raw.startswith(b"\xef\xbb\xbf") else b""
    text = raw[len(bom):].decode()
    lines = text.splitlines(keepends=True)
    plain = [line.rstrip("\r\n") for line in lines]
    newline = "\r\n" if "\r\n" in text else "\n"
    pointers_for_app = pointers()[name].replace(MARKER + "\n", "", 1).splitlines()
    pointer = pointers_for_app[0]
    pattern = re.escape(pointer).replace(re.escape((REPO / "personal-rules.md").as_posix()), r".+/personal-rules\.md")
    if name == "codex.md":
        pattern = pattern.replace(
            re.escape(", as well as AGENTS.md in the repo root when working in a repo"),
            f"(?:{re.escape(', as well as AGENTS.md in the repo root when working in a repo')})?",
        )
    start = end = 0
    if MARKER in text or END in text:
        if text.count(MARKER) != 1 or plain.count(MARKER) != 1 or text.count(END) > 1:
            raise ValueError(f"Ambiguous rules markers in {name}")
        start = plain.index(MARKER)
        if len(lines) <= start + 1 or not re.fullmatch(pattern, plain[start + 1]):
            raise ValueError(f"Unexpected rules pointer in {name}")
        end = start + 2
        if name == "agy.md" and end < len(plain) and re.fullmatch(
            r"@\[agy rules\]\(.+/install/agy/rules\.md\)", plain[end]
        ):
            end += 1
        if END in text:
            if plain[end:end+1] != [END]:
                raise ValueError(f"Unexpected content in managed block in {name}")
            end += 1
        elif name == "CLAUDE.md":
            raise ValueError("Incomplete Claude rules block")
    elif name == "CLAUDE.md" and plain and re.fullmatch(pattern, plain[0]):
        if not remove:
            end = 1
    block = [] if remove else [item + newline for item in (MARKER, *pointers_for_app, END)]
    return bom + "".join(lines[:start] + block + lines[end:]).encode()


def inventory(roots):
    """Discover current folder skills. Resolve symlinks before counting copies."""
    seen = {}
    for root in roots:
        files = [root / "SKILL.md"] if (root / "SKILL.md").is_file() else sorted(root.glob("*/SKILL.md"))
        for skill in files:
            text = skill.read_text(encoding="utf-8-sig")
            match = re.search(r"^name:\s*(.+)$", text.split("---\n", 2)[1], re.M) if text.startswith("---\n") else None
            name = match.group(1).strip(" \"'") if match else skill.parent.name
            seen.setdefault(name, {})[skill.resolve()] = skill
    return seen


def configure(home, files, remove=False, preview=False, assume_clients=()):
    changes = {}
    links = set()
    rules = REPO / "personal-rules.md"
    assumed = set(assume_clients)
    for cmd, name in VENDORS.items():
        if not (shutil.which(cmd) or cmd in assumed):
            print("Skip missing CLI:", cmd)
            continue
        path = files[name]
        old = read_file(path, name == "codex.md")
        new = update_rules(old, name, remove)
        if name == "codex.md" and not remove and new == update_rules(None, "codex.md"):
            if not (path.is_symlink() and path.resolve() == rules.resolve()):
                changes[path] = new
                links.add(path)
        elif new != (old or b""):
            changes[path] = new
    if not remove and (shutil.which("agy") or "agy" in assumed):
        path = files["skills.json"]
        data = config(path)
        entries = data["entries"]
        before = list(entries)
        # Never drop a custom entry here: equal skill names do not prove equal content.
        # The legacy ~/.claude/skills entry is dropped: skillshare now shares those tools
        # through ~/.agents/skills, so reading Claude's folder only risks a duplicate.
        entries[:] = [e for e in entries if e["path"] != LEGACY_CLAUDE_SKILLS]
        if not any(e["path"] == SHARED_SKILLS for e in entries):
            entries.append({"path": SHARED_SKILLS})
        # Windows agy skips directory junctions in ~/.agents/skills/, so register
        # the real Skillshare skills directory dynamically (never hardcoded in Git).
        if os.name == "nt":
            ss_skills = (REPO / "install/shared/skillshare/skills")
            ss_path = ss_skills.as_posix()
            entries[:] = [
                e for e in entries
                if not (e["path"].endswith("/install/shared/skillshare/skills") and e["path"] != ss_path and not Path(e["path"]).is_dir())
            ]
            if ss_skills.is_dir() and not any(e["path"] == ss_path for e in entries):
                entries.append({"path": ss_path})
        if entries != before:
            changes[path] = (json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode()
    for path in changes:
        print("Would update" if preview else "Update", path)
    if remove:
        print("Keep shared skills, programs and plugins with unverified ownership.")
    if not preview:
        for path, data in changes.items():
            if path in links:
                try:
                    atomic_symlink(path, rules)
                    continue
                except OSError:
                    pass
            atomic_write(path, data)


def parse_list_line(text):
    s = text.strip()
    if not s or s.startswith("#") or "|" not in s:
        return None
    os_tag = None
    for tag in ("mac:", "win:"):
        if s.startswith(tag):
            os_tag = tag[:-1]
            s = s[len(tag):].lstrip()
            break
    kind = "install"
    for tag in ("update:", "remove:"):
        if s.startswith(tag):
            kind = tag[:-1]
            s = s[len(tag):].lstrip()
            break
    item, command = s.split("|", 1)
    item, command = item.strip(), command.strip()
    return (os_tag, kind, item, command) if item and command else None


def setup_lines():
    """Every line of the install lists that is not a comment."""
    return [line for vendor in SETUP_LISTS
            if (path := REPO / "install" / vendor / "setup.txt").is_file()
            for line in path.read_text(encoding="utf-8-sig").splitlines()
            if not line.strip().startswith("#")]


def remove_tool(name, apply, save=lambda: None):
    other_os = "mac" if os.name == "nt" else "win"
    items = [parsed for line in setup_lines() if (parsed := parse_list_line(line))]
    if name not in {item for _, _, item, _ in items}:
        # the plugin's own name works too, e.g. chat-inventory for mod-local-chat-inventory
        name = next((item for _, _, item, cmd in items
                     if re.search(rf"claude plugin install {re.escape(name)}(?![\w.-])", cmd)), name)
    exact_found = False
    exact_has_cmd = False
    commands = []
    seen_cmds = set()
    plugin_names = set()
    file_updates = []
    for vendor in SETUP_LISTS:
        path = REPO / "install" / vendor / "setup.txt"
        if not path.is_file():
            continue
        raw = path.read_bytes()
        kept = []
        dropped = []
        for idx, raw_line in enumerate(raw.splitlines(keepends=True)):
            parsed = parse_list_line(raw_line.decode("utf-8-sig" if idx == 0 else "utf-8"))
            if not parsed or (parsed[2] != name and not parsed[2].startswith(name + "-")):
                kept.append(raw_line)
                continue
            os_tag, kind, item, cmd = parsed
            imported = re.search(r"skillshare plugin import .*?--name ([\w.-]+)", cmd)
            if imported:
                raise ValueError(
                    f"{item} is managed by Skillshare. Preview with skillshare plugin remove "
                    f"{imported[1]} -g --dry-run --no-tui and review the Claude bootstrap lines."
                )
            dropped.append(item)
            if item == name:
                exact_found = True
            plugin_names.update(re.findall(r"(?:claude plugin (?:update|install)|skills@latest remove|skillshare uninstall) ([\w.-]+)", cmd))
            if os_tag != other_os:
                line_cmds = [cmd] if kind == "remove" else []
                for pid in re.findall(r"claude plugin (?:update|install) ([\w.-]+@[\w.-]+)", cmd):
                    line_cmds.append(f"claude plugin uninstall {pid} --keep-data")
                if item == name and line_cmds:
                    exact_has_cmd = True
                for run_cmd in line_cmds:
                    if run_cmd not in seen_cmds:
                        seen_cmds.add(run_cmd)
                        commands.append((vendor, run_cmd))
        if dropped:
            file_updates.append((path, f"install/{vendor}/setup.txt", dropped, b"".join(kept)))
    if not exact_found or not exact_has_cmd:
        raise ValueError(f"{name}: shared program or no remove command; nothing changed")
    tools_path = REPO / "wiki/tools.md"
    deleted_wiki = []
    wiki_mentions = []
    new_tools = None
    if tools_path.is_file():
        keys = {name} | plugin_names
        raw_tools = tools_path.read_bytes()
        kept_tools = []
        for lineno, raw_line in enumerate(raw_tools.splitlines(keepends=True), 1):
            text = raw_line.decode("utf-8-sig" if lineno == 1 else "utf-8")
            if any(text.startswith((f"| `{k}`", f"| [{k}]")) for k in keys):
                deleted_wiki.append((lineno, text.strip()))
            else:
                kept_tools.append(raw_line)
                if any(re.search(rf"(?<![\w-]){re.escape(k)}\b", text, re.I) for k in keys):
                    wiki_mentions.append(lineno)
        if deleted_wiki:
            new_tools = b"".join(kept_tools)
    run_cmds = []
    for vendor, cmd in commands:
        if vendor in VENDORS and not shutil.which(vendor):
            print(f"Skip missing CLI ({vendor}):", cmd)
        else:
            print("Command:", cmd)
            run_cmds.append(cmd)
    for _, rel, dropped, _ in file_updates:
        for item in dropped:
            print("Remove line:", rel, item)
    for lineno, row in deleted_wiki:
        print(f"Remove wiki/tools.md:{lineno}:", row)
    if wiki_mentions:
        print("Edit wiki/tools.md by hand (mentions on lines " + ", ".join(str(n) for n in wiki_mentions) + ").")
    if not apply:
        if sys.stdin.isatty():
            if input("Remove? [y/N] ").strip().lower() != "y":
                return
        else:
            print("Preview only. Repeat with --apply (PowerShell: -Apply) to remove.")
            return
    save()
    env = {**os.environ, "repo": str(REPO)}
    for cmd in run_cmds:
        if os.name == "nt":
            ps_repo = str(REPO).replace("'", "''")
            argv = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", f"$repo='{ps_repo}'; {cmd}"]
        else:
            argv = ["bash", "-c", cmd]
        result = subprocess.run(argv, stdin=subprocess.DEVNULL, env=env)
        if result.returncode != 0:
            raise ValueError(f"Remove command failed ({result.returncode}): {cmd}")
    for path, _, _, data in file_updates:
        atomic_write(path, data)
    if new_tools is not None:
        atomic_write(tools_path, new_tools)
    print("Commit and push, then on the other machine pull and run Doctor: it names what is still installed there.")


def expected_plugins():
    skip = "mac:" if os.name == "nt" else "win:"
    names = set()
    for line in (REPO / "install/claude/setup.txt").read_text(encoding="utf-8").splitlines():
        if not line.strip().startswith(("#", skip)):
            names.update(re.findall(r"claude plugin install ([\w-]+)", line))
    return names


def local_mod_versions(installed, expected):
    root = REPO / "install/claude/local/mods"
    catalog = root / ".claude-plugin/marketplace.json"
    if not catalog.is_file():
        return
    for entry in json.loads(catalog.read_text(encoding="utf-8-sig"))["plugins"]:
        name = entry["name"]
        if name not in expected:
            continue
        manifest = root / entry["source"] / ".claude-plugin/plugin.json"
        source = json.loads(manifest.read_text(encoding="utf-8-sig")).get("version") if manifest.is_file() else None
        records = installed.get("plugins", {}).get(name + "@local-mods", [])
        versions = [r.get("version") for r in records if r.get("scope") == "user"]
        market = entry.get("version")
        ok = bool(source) and source == market and versions == [source]
        yield f"{name} source={source} marketplace={market} user={versions}", ok


def claude_plugin_skill_roots(installed):
    roots = []
    for key, records in installed.get("plugins", {}).items():
        pname = key.split("@")[0]
        for rec in records if isinstance(records, list) else ():
            if not isinstance(rec, dict) or not rec.get("installPath"):
                continue
            base = Path(rec["installPath"])
            if not base.is_dir():
                continue
            declared = (rec.get("entryDeclarations") or {}).get("skills")
            if not declared and (mp := base / ".claude-plugin/marketplace.json").is_file():
                for plug in json.loads(mp.read_text(encoding="utf-8-sig")).get("plugins", ()):
                    if plug.get("name") == pname and isinstance(plug.get("skills"), list):
                        declared = plug["skills"]
                        break
            if isinstance(declared, list):
                for rel in declared:
                    if (target := base / rel).is_dir():
                        roots.append(target)
            elif (default := base / "skills").is_dir():
                roots.append(default)
    return roots


def skillshare_config_dir(home):
    if os.name == "nt":
        appdata = Path(os.environ["APPDATA"]) if home == Path.home() and os.environ.get("APPDATA") else home / "AppData/Roaming"
        return appdata / "skillshare"
    return home / ".config/skillshare"


def doctor(home, files):
    issues = []

    def check(label, ok):
        print("OK" if ok else "CHECK", label)
        if not ok:
            issues.append(label)

    check("personal-rules.md", (REPO / "personal-rules.md").is_file())
    listed = "\n".join(setup_lines())
    for cmd in ("git", "node", "uv", "jq", "ffmpeg", "pandoc", "pdftoppm"):
        check(cmd, shutil.which(cmd) is not None)
    for cmd in ("agent-reach", "graphify", "browser-use"):
        if cmd in listed:
            check(cmd, shutil.which(cmd) is not None)
    rules = REPO / "personal-rules.md"
    for cmd, name in VENDORS.items():
        if not shutil.which(cmd):
            print("Skip missing CLI:", cmd)
            continue
        pointer = pointers()[name]
        path = files[name]
        linked = name == "codex.md" and path.exists() and rules.exists() and path.samefile(rules)
        text = "" if linked or not path.exists() else path.read_text(encoding="utf-8-sig")
        check(str(path), linked or "\n" + pointer + "\n" in "\n" + text + "\n")
    claude = files["CLAUDE.md"].parent
    claude_plugin_roots = []
    if shutil.which("claude"):
        registry = claude / "plugins/installed_plugins.json"
        installed = json.loads(registry.read_text(encoding="utf-8-sig")) if registry.exists() else {}
        if not isinstance(installed, dict) or not isinstance(installed.get("plugins", {}), dict):
            raise ValueError("Invalid Claude plugin registry")
        plugins = {key.split("@")[0] for key, records in installed.get("plugins", {}).items() if records}
        claude_plugin_roots = claude_plugin_skill_roots(installed)
        expected = expected_plugins()
        missing = sorted(expected - plugins)
        extra = sorted(plugins - expected)
        if extra:
            print("Additional plugin registrations:", ", ".join(extra), "(remove one: claude plugin uninstall NAME)")
        check("Claude plugin registrations" + (" missing " + ", ".join(missing) if missing else ""), not missing)
        for label, ok in local_mod_versions(installed, expected):
            check(label, ok)
    shared = home / ".agents/skills"
    ss_repo = REPO / "install/shared/skillshare"
    if (ss_repo / "config.yaml").is_file():
        ss_link = skillshare_config_dir(home)
        check("Skillshare config link", ss_link.exists() and ss_link.samefile(ss_repo))
    # Skillshare tracks folder names, which can differ from SKILL.md names.
    metadata = REPO / "install/shared/skillshare/skills/.metadata.json"
    managed = json.loads(metadata.read_text(encoding="utf-8-sig"))["entries"] if metadata.exists() else {}
    if managed:
        check("skillshare", shutil.which("skillshare") is not None)
        missing = sorted(name for name in managed if not (shared / name / "SKILL.md").is_file())
        check("Skillshare shared skills" + (" missing " + ", ".join(missing) if missing else ""), not missing)
    unlisted_roots = [shared] + ([claude / "skills"] if shutil.which("claude") else [])
    unlisted = sorted(
        name for name, paths in inventory(unlisted_roots).items()
        if any(skill.parent.name not in managed for skill in paths.values())
        and not re.search(rf"(?<![\w-]){re.escape(name)}(?![\w-])", listed)
    )
    if unlisted:
        print("Not in the install lists:", ", ".join(unlisted))
    apps = {}  # folders each app loads, so a copy per app is not a duplicate
    if shutil.which("claude"):
        apps["claude"] = [claude / "skills"]
    if shutil.which("agy"):
        entries = [e["path"] for e in config(files["skills.json"])["entries"]]
        check(SHARED_SKILLS, entries.count(SHARED_SKILLS) == 1 and shared.is_dir())
        settings = files["skills.json"].parent
        apps["agy"] = [home / e[2:] if e.startswith(("~/", "~\\")) else Path(e) for e in entries]
        apps["agy"] += [settings.parent / "skills", settings / "skills", *(settings / "plugins").glob("*/skills")]
    if shutil.which("codex"):
        apps["codex"] = [shared, files["codex.md"].parent / "skills"]
    roots = {root: None for folders in apps.values() for root in folders}
    for root in roots:
        for link in sorted(root.glob("*")):
            if link.is_symlink() and not link.exists():
                check(f"Broken skill link {link}", False)
    seen = inventory(roots)
    print("Skill names on disk (runtime loading and context usage unverified):", len(seen))
    print(", ".join(sorted(seen)))
    for app, folders in apps.items():
        for name, paths in sorted(inventory(folders).items()):
            # install/agy/rules.md selects Superpowers only for this known pair.
            if app == "agy" and name == "test-driven-development" and set(paths.values()) == {
                settings / "plugins" / plugin / "skills" / name / "SKILL.md"
                for plugin in ("agent-skills", "superpowers")
            }:
                print(f"Known overlap in agy: {name} (default Superpowers, Agent Skills by request)")
            elif len(paths) > 1:
                check(f"Possible duplicate in {app}: {name} in " + ", ".join(str(p.parent) for p in paths.values()), False)
    if claude_plugin_roots:
        direct_claude = inventory([claude / "skills"])
        plugin_claude = inventory(claude_plugin_roots)
        for name in sorted(direct_claude.keys() & plugin_claude.keys()):
            combined = {**direct_claude[name], **plugin_claude[name]}
            if len(combined) > 1:
                check(f"Possible duplicate in claude: {name} in " + ", ".join(str(p.parent) for p in combined.values()), False)
    print("Checks needing review:", len(issues))
    return int(bool(issues))


def rea_registered(home, vendor):
    skills = home / (".claude" if vendor == "claude" else ".agents") / "skills"
    skill = skills / "reverse-engineer-anything/SKILL.md"
    if vendor == "codex":
        # Let Codex parse its TOML, including quoted server names, on Python 3.8+.
        command = shutil.which("codex")
        if not command:
            raise ValueError("Codex CLI is unavailable")
        result = subprocess.run([command, "mcp", "list", "--json"], stdout=subprocess.PIPE)
        if result.returncode:
            raise ValueError("Could not read Codex MCP registrations")
        return skill.is_file() and any(item["name"] == "rea" for item in json.loads(result.stdout))
    path = home / (".claude.json" if vendor == "claude" else ".gemini/config/mcp_config.json")
    if not path.exists():
        return False
    text = path.read_text(encoding="utf-8-sig")
    if not text.strip():
        return False
    data = json.loads(text)
    if not isinstance(data, dict) or not isinstance(data.get("mcpServers", {}), dict):
        raise ValueError(f"Invalid MCP configuration in {path}")
    server = data.get("mcpServers", {}).get("rea")
    return skill.is_file() and isinstance(server, dict) and bool(server.get("command"))


def update_skillshare_plugins(runner=subprocess.run):
    print("Checking Skillshare plugins for updates...", flush=True)
    t0 = time.monotonic()
    check = runner(["skillshare", "plugin", "check", "-g", "--json"],
                   stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if check.returncode:
        detail = (check.stderr or check.stdout or "").strip()
        raise ValueError(f"skillshare plugin check failed{': ' + detail if detail else ''}")
    try:
        data = json.loads(check.stdout)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON from skillshare plugin check: {exc}") from exc
    to_update = []
    for item in data.get("changes", []):
        if isinstance(item, dict) and item.get("action") == "update-available":
            name = item.get("name")
            if name and name not in to_update:
                to_update.append(name)
    if not to_update:
        print(f"All Skillshare plugins are up to date ({int(time.monotonic() - t0)}s).", flush=True)
        return 0
    print(f"Found {len(to_update)} plugin(s) with updates ({int(time.monotonic() - t0)}s): {', '.join(to_update)}", flush=True)
    failed = []
    for idx, name in enumerate(to_update, 1):
        started = time.monotonic()
        print(f"  [{idx}/{len(to_update)}] Updating plugin: {name}...", flush=True)
        res = runner(["skillshare", "plugin", "update", name, "-g", "--no-tui"])
        elapsed = int(time.monotonic() - started)
        if res.returncode:
            print(f"  FAIL [{idx}/{len(to_update)}] {name} ({elapsed}s)", flush=True)
            failed.append(name)
        else:
            print(f"  OK [{idx}/{len(to_update)}] {name} ({elapsed}s)", flush=True)
    if failed:
        raise ValueError(f"Failed to update Skillshare plugins: {', '.join(failed)}")
    return 0


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("--claude", type=Path)
    parser.add_argument("--codex", type=Path)
    parser.add_argument("--agy", type=Path)
    actions = parser.add_mutually_exclusive_group(required=True)
    for action in ("doctor", "backup", "prepare", "configure", "uninstall", "update-plugins"):
        actions.add_argument("--" + action, action="store_true")
    actions.add_argument("--opencode-rules", choices=("install", "remove"))
    actions.add_argument("--check-rea", choices=VENDORS)
    actions.add_argument("--restore")
    actions.add_argument("--remove")
    actions.add_argument("--resolve-clients")
    actions.add_argument("--install-clients")
    parser.add_argument("--clients")
    parser.add_argument("--preview", action="store_true")
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    home = Path.home()
    files = targets(home, args.claude, args.codex, args.agy)
    root = home / ".secondbrain-backups"
    if args.restore is not None and not args.restore:
        parser.error("Missing backup ID")
    if args.remove is not None and not args.remove:
        parser.error("Missing tool name")
    if args.apply and not (args.restore or args.remove or args.uninstall):
        parser.error("--apply requires --restore, --remove or --uninstall")
    if args.clients is not None and not (args.prepare or (args.configure and args.preview)):
        parser.error("--clients requires --prepare or --configure --preview")
    if args.preview and not (args.configure or args.uninstall or args.install_clients is not None):
        parser.error("--preview requires --configure, --uninstall or --install-clients")
    if args.resolve_clients is not None:
        print(" ".join(parse_clients(args.resolve_clients)))
        return 0
    if args.install_clients is not None:
        install_clients(args.install_clients, preview=args.preview)
        return 0
    if args.opencode_rules:
        opencode_rules(home, remove=args.opencode_rules == "remove", copy=os.name == "nt")
        return 0
    if args.check_rea:
        # Install lists handle only the missing case. Invalid JSON must stop setup.
        return 0 if rea_registered(home, args.check_rea) else 3
    if args.update_plugins:
        return update_skillshare_plugins()
    if args.doctor:
        return doctor(home, files)
    if args.restore is not None:
        restore(root, files, args.restore, args.apply)
    elif args.remove is not None:
        remove_tool(args.remove, args.apply, lambda: backup(root, files))
    elif args.configure or args.uninstall:
        preview = args.preview or (args.uninstall and not args.apply)
        if args.uninstall and not preview:
            backup(root, files)
        assume = parse_clients(args.clients) if args.clients is not None else ()
        configure(home, files, args.uninstall, preview, assume)
    else:
        if args.prepare:
            assume = parse_clients(args.clients) if args.clients is not None else ()
            configure(home, files, preview=True, assume_clients=assume)
        backup(root, files)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError) as error:
        sys.exit(f"Maintenance stopped: {error}")
