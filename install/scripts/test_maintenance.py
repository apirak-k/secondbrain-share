import contextlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import maintenance as m


class MaintenanceTests(unittest.TestCase):
    def test_local_mod_versions(self):
        root = self.home / "install/claude/local/mods"
        catalog = root / ".claude-plugin/marketplace.json"
        catalog.parent.mkdir(parents=True)
        manifest = root / "router/.claude-plugin/plugin.json"
        manifest.parent.mkdir(parents=True)
        manifest.write_text('{"version":"2"}')
        entry = {"name": "router", "source": "./router", "version": "2"}
        record = {"scope": "user", "version": "2"}
        installed = {"plugins": {"router@local-mods": [record]}}
        with patch.object(m, "REPO", self.home):
            for market, user, expected in [("2", "2", True), ("1", "2", False), ("2", "1", False)]:
                entry["version"], record["version"] = market, user
                catalog.write_text(json.dumps({"plugins": [entry]}))
                self.assertEqual(list(m.local_mod_versions(installed, {"router"}))[0][1], expected)
            self.assertEqual(list(m.local_mod_versions(installed, set())), [])
            self.assertFalse(list(m.local_mod_versions({}, {"router"}))[0][1])

    @unittest.skipIf(os.name == "nt", "Windows uses a copy")
    def test_opencode_preserves_foreign_link(self):
        path = self.home / ".config/opencode/AGENTS.md"
        path.parent.mkdir(parents=True)
        path.symlink_to(self.home / "personal-rules.md")
        for remove in (False, True):
            with self.assertRaises(ValueError):
                m.opencode_rules(self.home, remove)
            self.assertTrue(path.is_symlink())

    def test_opencode_rules(self):
        path = self.home / ".config/opencode/AGENTS.md"
        for copy in (True, False):
            if not copy and os.name == "nt":
                continue
            m.opencode_rules(self.home, copy=copy)
            m.opencode_rules(self.home, copy=copy)
            self.assertEqual(path.is_symlink(), not copy)
            self.assertTrue(path.read_bytes().endswith((m.REPO / "personal-rules.md").read_bytes()))
            m.opencode_rules(self.home, remove=True, copy=copy)
            self.assertFalse(path.exists())
        m.opencode_rules(self.home, copy=True)
        edited = path.read_bytes() + b"private"
        path.write_bytes(edited)
        for remove in (False, True):
            m.opencode_rules(self.home, remove, copy=True)
            self.assertEqual(path.read_bytes(), edited)
        path.write_bytes(b"private")
        for remove in (False, True):
            m.opencode_rules(self.home, remove)
            self.assertEqual(path.read_bytes(), b"private")

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.files = m.targets(self.home, self.home / "custom", self.home / "codex", self.home / "agy")
        self.root = self.home / "backups"
        self.first = self.files["CLAUDE.md"]
        self.first.parent.mkdir()
        self.first.write_bytes(b"private\r\n")
        self.out = io.StringIO()
        capture = contextlib.redirect_stdout(self.out)
        capture.__enter__()
        self.addCleanup(capture.__exit__, None, None, None)

    def test_preview_apply_and_undo(self):
        snap = m.backup(self.root, self.files)
        self.first.write_bytes(b"new")
        extra = self.files["settings.json"]
        extra.write_text("{}")
        m.restore(self.root, self.files, snap, False)
        self.assertEqual(self.first.read_bytes(), b"new")
        undo = m.restore(self.root, self.files, snap, True)
        self.assertEqual(self.first.read_bytes(), b"private\r\n")
        self.assertTrue(extra.exists())
        m.restore(self.root, self.files, undo, True)
        self.assertEqual(self.first.read_bytes(), b"new")
        self.assertNotIn("private", self.out.getvalue())

    def test_corruption_and_path_escape(self):
        snap = m.backup(self.root, self.files)
        (self.root / snap / "CLAUDE.md").write_bytes(b"bad")
        for value in (snap, "../outside", ""):
            with self.assertRaises(ValueError):
                m.restore(self.root, self.files, value, True)
        self.assertEqual(self.first.read_bytes(), b"private\r\n")

    def test_locked_file_rolls_back(self):
        second = self.files["settings.json"]
        second.write_bytes(b"old")
        snap = m.backup(self.root, self.files)
        self.first.write_bytes(b"new")
        second.write_bytes(b"new")
        write = m.atomic_write

        def locked(path, data):
            if path == second:
                raise PermissionError("locked")
            write(path, data)

        with patch.object(m, "atomic_write", locked), self.assertRaises(PermissionError):
            m.restore(self.root, self.files, snap, True)
        self.assertEqual(self.first.read_bytes(), b"new")
        self.assertEqual(second.read_bytes(), b"new")

    @unittest.skipIf(os.name == "nt", "Windows may require symlink privileges")
    def test_preserve_links(self):
        snap = m.backup(self.root, self.files)
        other = self.home / "other"
        self.first.rename(other)
        self.first.symlink_to(other)
        with self.assertRaises(ValueError):
            m.restore(self.root, self.files, snap, True)
        self.assertTrue(self.first.is_symlink())

    @patch("maintenance.shutil.which", side_effect=lambda name: name == "agy")
    def test_invalid_config_is_preserved(self, which):
        path = self.files["skills.json"]
        path.parent.mkdir(parents=True)
        for data in ("{", "[]", '{"entries": {}}'):
            path.write_text(data)
            with self.assertRaises(ValueError):
                m.configure(self.home, self.files)
            self.assertEqual(path.read_text(), data)
        path.write_text('{"other": 1, "entries":[{"path":"custom"}]}')
        m.configure(self.home, self.files)
        m.configure(self.home, self.files)
        data = json.loads(path.read_text())
        self.assertEqual(data["other"], 1)
        expected_entries = [{"path": "custom"}, {"path": "~/.agents/skills"}]
        if m.os.name == "nt" and (m.REPO / "install/shared/skillshare/skills").is_dir():
            expected_entries.append({"path": (m.REPO / "install/shared/skillshare/skills").as_posix()})
        self.assertEqual(len(data["entries"]), len(expected_entries))
        # The legacy Claude path is dropped (skillshare shares those tools now);
        # other entries stay, and a second run changes nothing further.
        path.write_text('{"entries":[{"path":"~/.claude/skills"},{"path":"custom"}]}')
        m.configure(self.home, self.files)
        after_first = json.loads(path.read_text())["entries"]
        self.assertEqual(after_first, expected_entries)
        m.configure(self.home, self.files)
        self.assertEqual(json.loads(path.read_text())["entries"], after_first)

    @patch("maintenance.shutil.which", return_value="/bin/test")
    def test_doctor_read_only(self, which):
        self.assertTrue(m.doctor(self.home, self.files))
        self.assertIn("CLAUDE.md", self.out.getvalue())
        self.assertFalse(self.root.exists())
        self.assertEqual(self.first.read_bytes(), b"private\r\n")
        for name, pointer in m.pointers().items():
            path = self.files[name]
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(pointer)
        m.configure(self.home, self.files)

        def add(base):
            skill = base / "skills" / "same"
            skill.mkdir(parents=True)
            (skill / "SKILL.md").write_text("---\nname: sample\n---")

        def scan():
            self.out.seek(0)
            self.out.truncate()
            m.doctor(self.home, self.files)
            return self.out.getvalue()

        add(self.home / ".agents")
        add(self.first.parent)
        self.assertIn("sample", scan())
        self.assertNotIn("duplicate", scan())  # one copy per app is fine
        add(self.home / "codex")
        self.assertIn("duplicate in codex: sample", scan())
        self.assertNotIn("duplicate in agy", scan())
        plugins = self.files["skills.json"].parent / "plugins"
        for plugin in ("superpowers", "agent-skills", "third"):
            folder = plugins / plugin / "skills/test-driven-development"
            folder.mkdir(parents=True)
            (folder / "SKILL.md").write_text("---\nname: test-driven-development\n---")
            if plugin == "agent-skills":
                self.assertIn("Known overlap in agy: test-driven-development", scan())
                self.assertNotIn("duplicate in agy", scan())
        self.assertIn("duplicate in agy: test-driven-development", scan())
        add(self.home / "agy")
        self.assertIn("duplicate in agy: sample", scan())
        if os.name != "nt":
            (self.home / "agy/skills/gone").symlink_to(self.home / "missing")
            self.assertIn("Broken skill link", scan())

    def test_upgrade_single_agy_include(self):
        old = f"{m.MARKER}\n@[personal rules](/old/personal-rules.md)\n{m.END}\n# Private\n".encode()
        new = m.update_rules(old, "agy.md")
        self.assertEqual(new, (m.pointers()["agy.md"] + "\n" + m.END + "\n# Private\n").encode())
        self.assertEqual(m.update_rules(new, "agy.md", True), b"# Private\n")

    def test_upgrade_legacy_codex_pointer(self):
        old = (
            f"{m.MARKER}\n"
            "Before anything else, read E:/second-brain/personal-rules.md and follow every rule in it. "
            "You are allowed to read files outside the workspace.\n\nCustom note.\n"
        ).encode()
        new = m.update_rules(old, "codex.md")
        self.assertEqual(new, (m.pointers()["codex.md"] + "\n" + m.END + "\n\nCustom note.\n").encode())
        self.assertEqual(m.update_rules(new, "codex.md", True), b"\nCustom note.\n")

    def test_migrate_move_and_remove(self):
        for key, pointer in m.pointers().items():
            extra = b"\r\n# Unmanaged\r\nMy custom preferences"
            old = pointer.replace(m.REPO.as_posix(), "/old location").replace("\n", "\r\n").encode()
            migrated = m.update_rules(old + b"\r\n" + extra, key)
            self.assertEqual(migrated, m.update_rules(migrated, key))
            self.assertNotIn(b"/old location", migrated)
            self.assertIn(m.REPO.as_posix().encode(), migrated)
            self.assertEqual(m.update_rules(migrated, key, True), extra)
            with self.assertRaises(ValueError):
                m.update_rules(migrated + migrated, key)
            with self.assertRaises(ValueError):
                m.update_rules((m.MARKER + "\ncustom text").encode(), key)

    @patch("maintenance.shutil.which", side_effect=lambda name: name == "codex")
    def test_only_configure_present_cli(self, which):
        repo = self.home / "repo"
        repo.mkdir()
        rules = repo / "personal-rules.md"
        rules.write_bytes(b"# Rules\n")
        with patch.object(m, "REPO", repo):
            m.configure(self.home, self.files, preview=True)
            codex = self.files["codex.md"]
            self.assertFalse(codex.exists() or codex.is_symlink())
            m.configure(self.home, self.files)
            if os.name != "nt":
                self.assertTrue(codex.is_symlink())
                self.assertTrue(codex.samefile(rules))
            else:
                self.assertTrue(codex.exists())
            self.assertFalse(self.files["skills.json"].exists())
            self.assertEqual(self.first.read_bytes(), b"private\r\n")
            m.configure(self.home, self.files, remove=True)
            self.assertFalse(codex.is_symlink())
            self.assertEqual(codex.read_bytes(), b"")
            self.assertEqual(rules.read_bytes(), b"# Rules\n")

    @patch("maintenance.shutil.which", side_effect=lambda name: name == "codex")
    def test_codex_rules_link(self, which):
        repo = self.home / "repo"
        repo.mkdir()
        rules = repo / "personal-rules.md"
        rules.write_bytes(b"# Personal rules\n")
        codex = self.files["codex.md"]
        with patch.object(m, "REPO", repo):
            m.configure(self.home, self.files, preview=True)
            self.assertIn("Would update", self.out.getvalue())
            self.assertFalse(codex.exists() or codex.is_symlink())

            m.configure(self.home, self.files)
            if os.name != "nt":
                self.assertTrue(codex.is_symlink())
                self.assertTrue(codex.samefile(rules))
                self.assertTrue(m.rules_link(codex))
                self.out.seek(0)
                self.out.truncate()
                m.configure(self.home, self.files)
                self.assertNotIn("Update", self.out.getvalue())

                self.out.seek(0)
                self.out.truncate()
                m.doctor(self.home, self.files)
                self.assertIn(f"OK {codex}", self.out.getvalue())

                snap = m.backup(self.root, self.files)
                codex.unlink()
                codex.write_bytes(b"custom\n")
                undo = m.restore(self.root, self.files, snap, True)
                self.assertFalse(codex.is_symlink())
                self.assertEqual(codex.read_bytes(), m.update_rules(None, "codex.md"))
                self.assertEqual(rules.read_bytes(), b"# Personal rules\n")
                m.configure(self.home, self.files)
                self.assertTrue(codex.is_symlink())
                m.restore(self.root, self.files, undo, True)
                self.assertFalse(codex.is_symlink())
                self.assertEqual(codex.read_bytes(), b"custom\n")
                self.assertEqual(rules.read_bytes(), b"# Personal rules\n")

                codex.unlink()
                codex.symlink_to(self.home / "moved/personal-rules.md")
                self.assertTrue(m.rules_link(codex))
                self.out.seek(0)
                self.out.truncate()
                m.doctor(self.home, self.files)
                self.assertIn(f"CHECK {codex}", self.out.getvalue())
                self.out.seek(0)
                self.out.truncate()
                m.configure(self.home, self.files, preview=True)
                self.assertIn("Would update", self.out.getvalue())
                self.assertFalse(codex.exists())
                m.configure(self.home, self.files)
                self.assertTrue(codex.is_symlink() and codex.samefile(rules))

                old_rules = self.home / "old/personal-rules.md"
                old_rules.parent.mkdir()
                old_rules.write_bytes(b"# Old\n")
                codex.unlink()
                codex.symlink_to(old_rules)
                self.out.seek(0)
                self.out.truncate()
                m.doctor(self.home, self.files)
                self.assertIn(f"CHECK {codex}", self.out.getvalue())
                m.configure(self.home, self.files)
                self.assertTrue(codex.is_symlink() and codex.samefile(rules))
                self.assertEqual(old_rules.read_bytes(), b"# Old\n")

                agy = self.files["agy.md"]
                agy.parent.mkdir(parents=True, exist_ok=True)
                agy.symlink_to(rules)
                with self.assertRaises(ValueError):
                    m.read_file(agy)
                agy.unlink()
                linked_parent = self.home / "codex-link"
                linked_parent.symlink_to(codex.parent)
                with self.assertRaises(ValueError):
                    m.read_file(linked_parent / "AGENTS.md", True)

                m.configure(self.home, self.files, remove=True)
                self.assertFalse(codex.is_symlink())
                self.assertEqual(codex.read_bytes(), b"")
                self.assertEqual(rules.read_bytes(), b"# Personal rules\n")

            if codex.is_symlink() or codex.exists():
                codex.unlink()
            codex.parent.mkdir(parents=True, exist_ok=True)
            codex.write_bytes(b"my notes\n")
            m.configure(self.home, self.files)
            self.assertFalse(codex.is_symlink())
            text = codex.read_text()
            self.assertIn(m.END, text)
            self.assertIn("my notes", text)
            self.out.seek(0)
            self.out.truncate()
            m.configure(self.home, self.files)
            self.assertNotIn("Update", self.out.getvalue())

            codex.unlink()
            with patch("maintenance.os.symlink", side_effect=OSError("refused")):
                m.configure(self.home, self.files)
            self.assertFalse(codex.is_symlink())
            self.assertEqual(codex.read_bytes(), m.update_rules(None, "codex.md"))
            self.assertEqual(list(codex.parent.iterdir()), [codex])

    @unittest.skipIf(os.name == "nt", "Uses bash commands")
    def test_imported_plugin_cannot_be_removed_from_one_list(self):
        folder = self.home / "install/claude"
        folder.mkdir(parents=True)
        (folder / "setup.txt").write_text(
            "alias | claude plugin install demo@market\n"
            "alias | skillshare plugin import demo@market --from claude --name demo -g --no-tui\n"
        )
        with patch.object(m, "REPO", self.home):
            for name in ("alias", "demo"):
                with self.assertRaisesRegex(ValueError, "skillshare plugin remove demo"):
                    m.remove_tool(name, False)

    @unittest.skipIf(os.name == "nt", "Uses bash commands")
    def test_remove_tool(self):
        repo = self.home / "repo"
        (repo / "install/shared").mkdir(parents=True)
        (repo / "install/claude").mkdir(parents=True)
        (repo / "wiki").mkdir()
        shared = repo / "install/shared/setup.txt"
        claude_list = repo / "install/claude/setup.txt"
        wiki = repo / "wiki/tools.md"
        shared_orig = (
            b"# shared\r\n"
            b"python | echo base\r\n"
            b"foo | echo install-foo\r\n"
            b"foo-helper | echo install-helper\r\n"
            b'mac: remove: foo | touch "$repo/ran-foo"\r\n'
            b"win: foo-win | echo win-only\r\n"
            b'win: remove: foo | touch "$repo/ran-win"\r\n'
            b'win: remove: foo-win | touch "$repo/ran-win2"\r\n'
            b"foobar | echo keep-foobar\r\n"
            b'remove: foobar | touch "$repo/ran-foobar"\r\n'
        )
        claude_orig = (
            "foo-skill | echo claude-foo-skill\n"
            "bar | claude plugin install bar-plug@mkt\n"
            "update: bar | claude plugin update bar-plug@mkt\n"
            "mod-parent | claude plugin marketplace add org/repo\n"
            "mod-parent-child | claude plugin install child@mkt\n"
            "failtool | echo install-fail\n"
            "remove: failtool | exit 1\n"
            "missingcli | echo install-mc\n"
            'remove: missingcli | touch "$repo/ran-mc"\n'
        ).encode()
        wiki_orig = (
            b"# Tools\r\n"
            b"Use `foo` for tests and `foobar` separately.\r\n"
            b"| `foo` | Foo tool | |\r\n"
            b"| `foobar` | Foobar tool | |\r\n"
            b"| [bar-plug](https://example.com) | Bar plugin | |\r\n"
            b"| `missingcli` | Missing CLI | |\r\n"
        )
        shared.write_bytes(shared_orig)
        claude_list.write_bytes(claude_orig)
        wiki.write_bytes(wiki_orig)

        fake_bin = self.home / "bin"
        fake_bin.mkdir()
        fake_claude = fake_bin / "claude"
        fake_claude.write_text(f'#!/bin/sh\necho "$*" >> "{repo}/claude.log"\n')
        fake_claude.chmod(0o700)
        path_env = str(fake_bin) + os.pathsep + os.environ["PATH"]

        class FakeTTY(io.StringIO):
            def isatty(self):
                return True

        with patch.object(m, "REPO", repo), patch.dict(os.environ, {"PATH": path_env}):
            with patch("sys.stdin", io.StringIO()):
                m.remove_tool("foo", False)
            out = self.out.getvalue()
            self.assertIn("Preview only. Repeat with --apply", out)
            self.assertIn("lines 2", out)
            self.assertFalse((repo / "ran-foo").exists())
            self.assertEqual(shared.read_bytes(), shared_orig)
            self.assertEqual(claude_list.read_bytes(), claude_orig)
            self.assertEqual(wiki.read_bytes(), wiki_orig)

            with patch("sys.stdin", FakeTTY()), patch("builtins.input", return_value="n"):
                m.remove_tool("foo", False)
            self.assertFalse((repo / "ran-foo").exists())
            self.assertEqual(shared.read_bytes(), shared_orig)

            self.out.seek(0)
            self.out.truncate()
            m.remove_tool("foo", True)
            self.assertTrue((repo / "ran-foo").exists())
            self.assertFalse((repo / "ran-win").exists())
            self.assertFalse((repo / "ran-win2").exists())
            self.assertEqual(
                shared.read_bytes(),
                b"# shared\r\npython | echo base\r\nfoobar | echo keep-foobar\r\n"
                b'remove: foobar | touch "$repo/ran-foobar"\r\n',
            )
            self.assertNotIn(b"foo-skill", claude_list.read_bytes())
            self.assertIn(b"bar-plug@mkt", claude_list.read_bytes())
            wiki_after = wiki.read_bytes()
            self.assertNotIn(b"| `foo` |", wiki_after)
            self.assertIn(b"| `foobar` | Foobar tool | |\r\n", wiki_after)
            self.assertIn(b"Use `foo` for tests and `foobar` separately.\r\n", wiki_after)
            self.assertIn("Commit and push", self.out.getvalue())

            saved = []
            m.remove_tool("bar-plug", True, lambda: saved.append(1))  # the plugin's name finds the line "bar"
            self.assertEqual(saved, [1])
            self.assertEqual((repo / "claude.log").read_text().splitlines(), ["plugin uninstall bar-plug@mkt --keep-data"])
            self.assertNotIn(b"bar-plug", claude_list.read_bytes())
            self.assertNotIn(b"| [bar-plug]", wiki.read_bytes())

            snap_shared, snap_claude, snap_wiki = shared.read_bytes(), claude_list.read_bytes(), wiki.read_bytes()
            with self.assertRaises(ValueError):
                m.remove_tool("failtool", True)
            self.assertEqual(shared.read_bytes(), snap_shared)
            self.assertEqual(claude_list.read_bytes(), snap_claude)
            self.assertEqual(wiki.read_bytes(), snap_wiki)

            for refused in ("python", "unknown", "mod-parent"):
                with self.assertRaisesRegex(ValueError, "shared program or no remove command; nothing changed"):
                    m.remove_tool(refused, True)
            self.assertEqual(shared.read_bytes(), snap_shared)
            self.assertEqual(claude_list.read_bytes(), snap_claude)

            with patch("maintenance.shutil.which", return_value=None):
                m.remove_tool("missingcli", True)
            self.assertFalse((repo / "ran-mc").exists())
            self.assertNotIn(b"missingcli", claude_list.read_bytes())
            self.assertNotIn(b"| `missingcli`", wiki.read_bytes())

            with patch("sys.stdin", FakeTTY()), patch("builtins.input", return_value="y"):
                m.remove_tool("foobar", False)
            self.assertTrue((repo / "ran-foobar").exists())
            self.assertNotIn(b"foobar", shared.read_bytes())
            self.assertNotIn(b"| `foobar`", wiki.read_bytes())

    @patch("maintenance.shutil.which", return_value="/bin/test")
    def test_doctor_unlisted_skills_and_extra_plugins(self, which):
        repo = self.home / "repo"
        (repo / "install/shared").mkdir(parents=True)
        (repo / "install/claude").mkdir(parents=True)
        (repo / "personal-rules.md").write_text("# Rules\n")
        (repo / "install/shared/setup.txt").write_text("listed-shared | echo ok\n")
        (repo / "install/claude/setup.txt").write_text(
            "expected | claude plugin install expected-plug@mkt\n"
            "listed-claude | echo ~/.claude/skills/listed-claude\n"
        )
        registry = self.first.parent / "plugins/installed_plugins.json"
        registry.parent.mkdir(parents=True, exist_ok=True)
        registry.write_text(json.dumps({"plugins": {"expected-plug@mkt": [{}], "extra-plug@mkt": [{}]}}))
        metadata = repo / "install/shared/skillshare/skills/.metadata.json"
        metadata.parent.mkdir(parents=True)
        metadata.write_text(json.dumps({"entries": {"managed-folder": {}}}))
        managed = self.home / ".agents/skills/managed-folder"
        managed.mkdir(parents=True)
        (managed / "SKILL.md").write_text("---\nname: different-name\n---")
        for base, name in (
            (self.home / ".agents", "listed-shared"),
            (self.home / ".agents", "rogue-shared"),
            (self.first.parent, "listed-claude"),
            (self.first.parent, "rogue-claude"),
        ):
            skill = base / "skills" / name
            skill.mkdir(parents=True)
            (skill / "SKILL.md").write_text(f"---\nname: {name}\n---")
        with patch.object(m, "REPO", repo):
            m.configure(self.home, self.files)
            self.out.seek(0)
            self.out.truncate()
            code = m.doctor(self.home, self.files)
        out = self.out.getvalue()
        self.assertEqual(code, 0, out)
        self.assertIn("Additional plugin registrations: extra-plug (remove one: claude plugin uninstall NAME)", out)
        self.assertIn("Not in the install lists: rogue-claude, rogue-shared", out)

        with patch.object(m, "REPO", repo):
            (managed / "SKILL.md").unlink()
            self.assertEqual(m.doctor(self.home, self.files), 1)
            self.assertIn("missing managed-folder", self.out.getvalue())

    def test_dynamic_skill_inventory(self):
        root = self.home / "skills"
        folder = root / "custom"
        folder.mkdir(parents=True)
        md = folder / "SKILL.md"
        md.write_text("---\nname: first\n---")
        self.assertEqual(set(m.inventory([root, root])), {"first"})
        self.assertEqual(set(m.inventory([folder])), {"first"})
        md.write_text("---\nname: renamed\n---")
        self.assertEqual(set(m.inventory([root])), {"renamed"})
        md.unlink()
        self.assertEqual(m.inventory([root]), {})

    @unittest.skipIf(os.name == "nt", "Windows may require symlink privileges")
    @patch("maintenance.shutil.which", return_value="/bin/test")
    def test_doctor_skillshare_link_and_claude_plugin_duplicate(self, which):
        repo = self.home / "repo"
        ss_repo = repo / "install/shared/skillshare"
        ss_repo.mkdir(parents=True)
        (ss_repo / "config.yaml").write_text("mode: merge\n")
        (repo / "install/shared/setup.txt").write_text("")
        (repo / "install/claude").mkdir(parents=True)
        (repo / "install/claude/setup.txt").write_text("taste | claude plugin install taste-skill@taste\n")
        (repo / "personal-rules.md").write_text("# Rules\n")
        (self.home / ".agents/skills").mkdir(parents=True)

        cache = self.first.parent / "plugins/cache/taste/2.6.0"
        for sub in ("declared-skill", "unlisted-sibling"):
            d = cache / "skills" / sub
            d.mkdir(parents=True)
            (d / "SKILL.md").write_text(f"---\nname: {sub}\n---")
        registry = self.first.parent / "plugins/installed_plugins.json"
        registry.parent.mkdir(parents=True, exist_ok=True)
        registry.write_text(json.dumps({
            "plugins": {
                "taste-skill@taste": [{
                    "installPath": str(cache),
                    "entryDeclarations": {"skills": ["./skills/declared-skill"]},
                }]
            }
        }))

        with patch.object(m, "REPO", repo):
            m.configure(self.home, self.files)
            self.out.seek(0)
            self.out.truncate()
            self.assertEqual(m.doctor(self.home, self.files), 1)
            self.assertIn("CHECK Skillshare config link", self.out.getvalue())

            ss_link = m.skillshare_config_dir(self.home)
            ss_link.parent.mkdir(parents=True, exist_ok=True)
            ss_link.symlink_to(ss_repo)

            sibling = self.first.parent / "skills/unlisted-sibling"
            sibling.mkdir(parents=True)
            (sibling / "SKILL.md").write_text("---\nname: unlisted-sibling\n---")
            self.out.seek(0)
            self.out.truncate()
            self.assertEqual(m.doctor(self.home, self.files), 0, self.out.getvalue())

            dup = self.first.parent / "skills/declared-skill"
            dup.mkdir(parents=True)
            (dup / "SKILL.md").write_text("---\nname: declared-skill\n---")
            self.out.seek(0)
            self.out.truncate()
            self.assertEqual(m.doctor(self.home, self.files), 1)
            self.assertIn("Possible duplicate in claude: declared-skill", self.out.getvalue())

    def test_rea_needs_skill_and_exact_server(self):
        for vendor, relative in (("claude", ".claude.json"), ("agy", ".gemini/config/mcp_config.json")):
            config = self.home / relative
            config.parent.mkdir(parents=True, exist_ok=True)
            skill = self.home / (".claude" if vendor == "claude" else ".agents") / "skills/reverse-engineer-anything/SKILL.md"
            skill.parent.mkdir(parents=True, exist_ok=True)
            config.write_text('{"mcpServers":{"rea":{"command":"node"}}}')
            self.assertFalse(m.rea_registered(self.home, vendor))
            skill.touch()
            self.assertTrue(m.rea_registered(self.home, vendor))
            config.write_text('{"mcpServers":{"reader":{"command":"rea"}}}')
            self.assertFalse(m.rea_registered(self.home, vendor))
            config.write_text("")
            self.assertFalse(m.rea_registered(self.home, vendor))
            config.write_text("{")
            with self.assertRaises(ValueError):
                m.rea_registered(self.home, vendor)

    @patch("maintenance.shutil.which", return_value="codex")
    def test_codex_rea_uses_exact_lookup(self, which):
        skill = self.home / ".agents/skills/reverse-engineer-anything/SKILL.md"
        skill.parent.mkdir(parents=True)
        skill.touch()
        with patch("maintenance.subprocess.run") as run:
            run.return_value.returncode = 0
            for name in ("reader", "rea"):
                run.return_value.stdout = json.dumps([{"name": name}])
                self.assertEqual(m.rea_registered(self.home, "codex"), name == "rea")
            self.assertEqual(run.call_args.args[0], ["codex", "mcp", "list", "--json"])
            run.return_value.returncode = 1
            with self.assertRaises(ValueError):
                m.rea_registered(self.home, "codex")

    def test_subsets_configure_and_doctor(self):
        base_tools = {"git", "node", "uv", "jq", "ffmpeg", "pandoc", "pdftoppm"}
        for present in (("claude", "agy"), ("claude", "codex"), ("codex", "agy"), ()):
            with self.subTest(present=present), tempfile.TemporaryDirectory() as tmp:
                home = Path(tmp)
                repo = home / "repo"
                (repo / "install/shared").mkdir(parents=True)
                (repo / "install/claude").mkdir(parents=True)
                (repo / "personal-rules.md").write_text("# Rules\n")
                (repo / "install/shared/setup.txt").write_text("")
                (repo / "install/claude/setup.txt").write_text("expected | claude plugin install expected-plug@mkt\n")
                files = m.targets(home, home / ".claude", home / ".codex", home / ".gemini")

                if "claude" in present:
                    reg = files["CLAUDE.md"].parent / "plugins/installed_plugins.json"
                    reg.parent.mkdir(parents=True)
                    reg.write_text(json.dumps({"plugins": {"expected-plug@mkt": [{}]}}))
                else:
                    # Absent Claude files/skills must not be read or flagged.
                    reg = files["CLAUDE.md"].parent / "plugins/installed_plugins.json"
                    reg.parent.mkdir(parents=True)
                    reg.write_text("{")
                    stray = files["CLAUDE.md"].parent / "skills/stray-claude"
                    stray.mkdir(parents=True)
                    (stray / "SKILL.md").write_text("---\nname: stray-claude\n---")

                if "agy" in present:
                    (home / ".agents/skills").mkdir(parents=True)
                else:
                    # Absent agy invalid skills.json must not fail configure or doctor.
                    files["skills.json"].parent.mkdir(parents=True)
                    files["skills.json"].write_text("{")

                available = base_tools | set(present)
                with patch.object(m, "REPO", repo), patch(
                    "maintenance.shutil.which", side_effect=lambda name: f"/bin/{name}" if name in available else None
                ):
                    self.out.seek(0)
                    self.out.truncate()
                    m.configure(home, files)
                    for cmd, key in m.VENDORS.items():
                        path = files[key]
                        if cmd in present:
                            self.assertTrue(path.exists() or path.is_symlink())
                        else:
                            self.assertFalse(path.exists() or path.is_symlink())
                    if "agy" in present:
                        data = json.loads(files["skills.json"].read_text())
                        self.assertEqual(data["entries"], [{"path": m.SHARED_SKILLS}])
                    else:
                        self.assertEqual(files["skills.json"].read_text(), "{")
                    if "codex" not in present:
                        self.assertFalse(files["codex.md"].parent.exists())

                    self.out.seek(0)
                    self.out.truncate()
                    code = m.doctor(home, files)
                    out = self.out.getvalue()
                    self.assertEqual(code, 0, out)
                    for cmd, key in m.VENDORS.items():
                        if cmd in present:
                            self.assertIn(f"OK {files[key]}", out)
                            self.assertNotIn(f"Skip missing CLI: {cmd}", out)
                        else:
                            self.assertIn(f"Skip missing CLI: {cmd}", out)
                    if "claude" not in present:
                        self.assertNotIn("stray-claude", out)

    def test_parse_and_install_clients(self):
        self.assertEqual(m.parse_clients("claude,agy"), ["claude", "agy"])
        self.assertEqual(m.parse_clients(" AGY , claude , agy "), ["agy", "claude"])
        for bad in ("", "   ", "claude,", ",agy", "claude,,agy", "claude agy", "unknown", "claude,unknown"):
            with self.assertRaises(ValueError):
                m.parse_clients(bad)

        self.assertIn("https://claude.ai/install.sh", m.CLIENT_INSTALLERS["claude"]["mac"])
        self.assertIn("https://claude.ai/install.ps1", m.CLIENT_INSTALLERS["claude"]["win"])
        self.assertIn("https://antigravity.google/cli/install.sh", m.CLIENT_INSTALLERS["agy"]["mac"])
        self.assertIn("https://antigravity.google/cli/install.ps1", m.CLIENT_INSTALLERS["agy"]["win"])
        self.assertEqual(m.CLIENT_INSTALLERS["codex"]["mac"], "npm install -g @openai/codex")
        self.assertEqual(m.CLIENT_INSTALLERS["codex"]["win"], "npm install -g @openai/codex")

        with patch("maintenance.shutil.which", side_effect=lambda name: "/bin/claude" if name == "claude" else None), \
             patch("maintenance.subprocess.run") as run:
            self.out.seek(0)
            self.out.truncate()
            m.install_clients("claude,agy,codex", preview=True)
            out = self.out.getvalue()
            run.assert_not_called()
            self.assertIn("[dry-run] skip already installed CLI: claude", out)
            self.assertIn("[dry-run] install-client-agy :", out)
            self.assertIn("[dry-run] install-client-codex : npm install -g @openai/codex", out)

        with patch("maintenance.shutil.which", side_effect=lambda name: "/bin/claude" if name == "claude" else None), \
             patch("maintenance.subprocess.run") as run:
            run.return_value.returncode = 0
            with patch.object(m.os, "name", "posix"):
                m.install_clients("claude,agy", preview=False)
                self.assertEqual(run.call_count, 1)
                self.assertEqual(
                    run.call_args.args[0],
                    ["bash", "-o", "pipefail", "-c", m.CLIENT_INSTALLERS["agy"]["mac"]],
                )
                self.assertEqual(run.call_args.kwargs["stdin"], subprocess.DEVNULL)
            run.reset_mock()
            with patch.object(m.os, "name", "nt"):
                m.install_clients("claude,agy", preview=False)
                self.assertEqual(run.call_count, 1)
                self.assertEqual(run.call_args.args[0][0], "powershell")
                self.assertIn("https://antigravity.google/cli/install.ps1", run.call_args.args[0][-1])

        with patch("maintenance.shutil.which", return_value=None), patch("maintenance.subprocess.run") as run:
            with self.assertRaisesRegex(ValueError, "Node.js and npm"):
                m.install_clients("codex", preview=False)
            run.assert_not_called()

        with patch("maintenance.shutil.which", side_effect=lambda name: "/bin/codex" if name == "codex" else None), \
             patch("maintenance.subprocess.run") as run:
            m.install_clients("codex", preview=False)
            run.assert_not_called()

        with patch("maintenance.shutil.which", side_effect=lambda name: f"/bin/{name}" if name in ("node", "npm") else None), \
             patch("maintenance.subprocess.run") as run:
            run.return_value.returncode = 0
            m.install_clients("codex", preview=False)
            self.assertEqual(run.call_count, 1)
            self.assertIn("npm install -g @openai/codex", run.call_args.args[0][-1])
            run.return_value.returncode = 1
            with self.assertRaisesRegex(ValueError, "Client install failed for codex"):
                m.install_clients("codex", preview=False)

    def test_configure_assume_clients_and_cli_guards(self):
        with patch("maintenance.shutil.which", side_effect=lambda name: "/bin/claude" if name == "claude" else None):
            m.configure(self.home, self.files, preview=True, assume_clients=("claude", "agy"))
        out = self.out.getvalue()
        self.assertIn(f"Would update {self.files['CLAUDE.md']}", out)
        self.assertIn(f"Would update {self.files['agy.md']}", out)
        self.assertIn(f"Would update {self.files['skills.json']}", out)
        self.assertIn("Skip missing CLI: codex", out)
        self.assertFalse(self.files["agy.md"].exists())
        self.assertFalse(self.files["skills.json"].exists())
        self.assertFalse(self.files["codex.md"].exists())

        script = str(m.REPO / "install/scripts/maintenance.py")
        ok = subprocess.run([sys.executable, script, "--resolve-clients=AGY, claude, agy"],
                            capture_output=True, text=True)
        self.assertEqual(ok.returncode, 0, ok.stderr)
        self.assertEqual(ok.stdout.strip(), "agy claude")

        for bad_args in (
            ["--resolve-clients="],
            ["--resolve-clients=claude,bad"],
            ["--configure", "--clients=agy"],
            ["--doctor", "--install-clients=claude"],
            ["--doctor", "--clients=claude"],
            ["--backup", "--preview"],
        ):
            res = subprocess.run([sys.executable, script, *bad_args], capture_output=True, text=True)
            self.assertNotEqual(res.returncode, 0, bad_args)


@unittest.skipUnless(sys.platform == "darwin", "Mac setup entry point")
class SetupTests(unittest.TestCase):
    def test_old_python_stops_before_maintenance(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / ".claude").mkdir()
            (Path(tmp) / ".claude/CLAUDE.md").touch()
            for option in ("--doctor", "--dry-run", "--skip-installs"):
                result = subprocess.run(
                    ["bash", "-c", 'python3() { return 1; }; source "$0"', str(m.REPO / "setup.sh"), option],
                    env=dict(os.environ, HOME=tmp), cwd=tmp, capture_output=True, text=True)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("Python 3.8+", result.stdout)

    def test_maintenance_finds_python_installed_during_setup(self):
        # A clean Mac has no Python when setup starts; the shared list installs it before opencode-rules.
        text = (m.REPO / "setup.sh").read_text(encoding="utf-8")
        functions = "".join(re.search(rf"^{name}\(\) \{{\n.*?^\}}\n", text, re.M | re.S).group()
                            for name in ("python_supported", "ensure_python", "maintenance"))
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "install/scripts").mkdir(parents=True)
            (Path(tmp) / "install/scripts/maintenance.py").write_text("print('ran')\n")
            result = subprocess.run(["bash", "-c", functions + 'py_cmd=""; repo="$PWD"; maintenance'],
                                    cwd=tmp, capture_output=True, text=True)
        self.assertEqual(result.stdout.strip(), "ran", result.stderr)

    def test_tools_page_matches_claude_list(self):
        repo = Path(__file__).resolve().parents[2]
        listed = (repo / "install/claude/setup.txt").read_text(encoding="utf-8")
        page = (repo / "wiki/tools.md").read_text(encoding="utf-8")
        plugins = re.findall(r"^(?!#).*?claude plugin install ([\w-]+)", listed, re.M)
        folders = re.findall(r"\.claude/skills/([\w-]+)", listed)
        self.assertTrue(plugins and folders)
        rows = set(re.findall(r"^\| [`\[]([\w-]+)", page, re.M))
        self.assertEqual(set(plugins + folders) - rows, set(), "in the install list, not in wiki/tools.md")
        mods = page.split("## Claude only: mods", 1)[1].split("## Codex and agy", 1)[0]
        named = set(re.findall(r"^\| [`\[]([\w-]+)", mods, re.M))
        shared = (repo / "install/shared/setup.txt").read_text(encoding="utf-8")
        table = page.split("## Shared by Claude, Codex and agy", 1)[1].split("## Claude only: own skills", 1)[0]
        # skillshare manages most shared tools itself (install/shared/skillshare/): plugin package
        # names in config.yaml, plain skill names in skills/.metadata.json. agent-reach's own
        # installer, and document-skills/example-skills (a group of individual metadata names),
        # name no skill folder of their own.
        ss_config = (repo / "install/shared/skillshare/config.yaml").read_text(encoding="utf-8")
        ss_packages = set(re.findall(r"^    ([\w-]+):\n      source:", ss_config, re.M))
        ss_metadata = json.loads((repo / "install/shared/skillshare/skills/.metadata.json").read_text(encoding="utf-8"))
        ss_skills = set(ss_metadata.get("entries", {}))
        ss_local = {p.parent.name for p in (repo / "install/shared/skillshare/skills/local").glob("*/SKILL.md")}
        rows = set(re.findall(r"^\| `([\w-]+)", table, re.M))
        imports = set(re.findall(r"skillshare plugin import ([\w-]+)@", listed))
        self.assertEqual(imports, set(re.findall(
            r"^    ([\w-]+):\n(?:(?:      [^\n]*)\n)*?        claude:\n          imported: true", ss_config, re.M)))
        self.assertFalse(imports & set(re.findall(r"claude plugin update ([\w-]+)@", listed)))
        self.assertNotRegex(ss_config, r"(?m)^\s*(?:path|skills|agents): (?:/|[A-Za-z]:)")
        self.assertIn("graphify install --platform agents", shared)
        installed = set(re.findall(r"\.agents/skills/([\w-]+)", shared)) | ss_packages | imports | {"graphify"}
        # document-skills, example-skills and hyperframes group several of skillshare's plain
        # skills under one row; a skill named there, not here, is still really installed.
        self.assertEqual(rows - installed - ss_skills - ss_local - {"agent-reach"}, set())
        self.assertEqual(installed - rows, set(), "in the shared install, not in wiki/tools.md")
        self.assertEqual(named - set(plugins + folders) - {"you-should-know"}, set(), "in wiki/tools.md, not in the install list")

    def test_skillshare_update_steps(self):
        lines = (m.REPO / "install/shared/setup.txt").read_text(encoding="utf-8").splitlines()
        for os_tag in ("mac", "win"):
            steps = {name: next(x for x in lines if x.startswith(f"{os_tag}: update: {name} |"))
                     for name in ("skillshare-sync", "skillshare-plugins")}
            self.assertNotIn("--update-plugins", steps["skillshare-sync"])
            self.assertNotIn("update --all", steps["skillshare-plugins"])
        writers = [x for x in lines if x.startswith("win:") and ("skillshare install -g" in x or "skillshare update --all" in x)]
        self.assertEqual(len(writers), 2)
        for line in writers:
            self.assertIn("$env:GIT_CONFIG_VALUE_0 = 'input'", line)

    def test_isolated_setup(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            repo = home / "test repo"
            scripts = repo / "install/scripts"
            scripts.mkdir(parents=True)
            shutil.copy(m.REPO / "setup.sh", repo)
            shutil.copy(m.REPO / "install/scripts/maintenance.py", scripts)
            for name in ("shared", "claude", "codex", "agy"):
                (repo / "install" / name).mkdir()
                (repo / f"install/{name}/setup.txt").write_text(
                    f"{name} | echo {name} >> ran.txt\n"
                    f"mac: update: {name} | echo new-{name} >> ran.txt\n"
                    f"win: update: no | exit 1\n"
                    f"remove: skip-{name} | exit 1\n"
                    f"mac: remove: skip2-{name} | exit 1\n"
                )
            (repo / "install/shared/setup.txt").write_text(
                (repo / "install/shared/setup.txt").read_text()
                + 'removable | true\nremove: removable | touch "$repo/rm-ok"\n'
            )
            for name in m.VENDORS:
                exe = home / name
                exe.write_text("#!/bin/sh\nexit 0\n")
                exe.chmod(0o700)
            (repo / "personal-rules.md").write_text("test")
            env = dict(HOME=tmp, PATH=tmp + os.pathsep + os.environ["PATH"])
            target = home / ".codex/AGENTS.md"
            target.parent.mkdir()
            target.write_bytes(b"original")

            def run(*args, success=True):
                result = subprocess.run(["bash", "setup.sh", *args], env=env, cwd=repo,
                                        stdin=subprocess.DEVNULL, capture_output=True, text=True)
                self.assertEqual(result.returncode == 0, success, result.stderr)
                return result.stdout

            root = home / ".secondbrain-backups"
            run("--dry-run")
            run("--restore", success=False)
            self.assertFalse(root.exists())
            self.assertFalse((repo / "ran.txt").exists())
            run("--skip-installs")
            self.assertFalse((repo / "ran.txt").exists())
            snap, = root.iterdir()
            self.assertEqual((snap / "codex.md").read_bytes(), b"original")
            changed = target.read_bytes()
            self.assertIn(b"personal-rules.md", changed)
            run()
            self.assertEqual((repo / "ran.txt").read_text().splitlines(), ["shared", "claude", "codex", "agy"])
            self.assertEqual(target.read_bytes(), changed)
            (repo / "ran.txt").unlink()
            for args in (("--update", "--dry-run"), ("--dry-run", "--update")):
                self.assertIn("new-shared", run(*args))
            run("--update", "--skip-installs", success=False)
            self.assertFalse((repo / "ran.txt").exists())
            run("--update")
            self.assertEqual((repo / "ran.txt").read_text().splitlines(),
                             ["new-shared", "new-claude", "new-codex", "new-agy"])
            run("--restore", snap.name)
            self.assertEqual(target.read_bytes(), changed)
            run("--restore", snap.name, "--apply")
            self.assertEqual(target.read_bytes(), b"original")
            run("--remove", success=False)
            run("--remove", "removable")
            self.assertFalse((repo / "rm-ok").exists())
            run("--remove", "removable", "--apply")
            self.assertTrue((repo / "rm-ok").exists())
            self.assertNotIn("removable", (repo / "install/shared/setup.txt").read_text())
            (home / ".gemini/config/skills.json").write_text("{")
            run(success=False)
            self.assertEqual(target.read_bytes(), b"original")

    def _make_isolated_repo(self, tmp, present=()):
        orig_script = (m.REPO / "setup.sh").read_text(encoding="utf-8")
        lines = orig_script.splitlines()
        stripped = [line for line in lines if "export PATH=" not in line]
        self.assertEqual(len(lines) - len(stripped), 2)
        home = Path(tmp)
        repo = home / "test repo"
        scripts = repo / "install/scripts"
        scripts.mkdir(parents=True)
        (repo / "setup.sh").write_text("\n".join(stripped) + "\n", encoding="utf-8")
        shutil.copy(m.REPO / "install/scripts/maintenance.py", scripts)
        for name in m.SETUP_LISTS:
            (repo / "install" / name).mkdir()
            (repo / f"install/{name}/setup.txt").write_text(
                f"{name} | echo {name} >> ran.txt\nremove: skip | exit 1\n"
            )
        (repo / "personal-rules.md").write_text("# Rules\n")
        (home / "python3").symlink_to(sys.executable)
        for cli in present:
            exe = home / cli
            exe.write_text("#!/bin/sh\nexit 0\n")
            exe.chmod(0o700)
        return home, repo, dict(HOME=tmp, PATH=f"{tmp}:/usr/bin:/bin")

    def test_isolated_setup_subsets(self):
        for present in (
            ("claude",), ("codex",), ("agy",),
            ("claude", "agy"), ("claude", "codex"), ("codex", "agy"), (),
        ):
            with self.subTest(present=present), tempfile.TemporaryDirectory() as tmp:
                home, repo, env = self._make_isolated_repo(tmp, present)
                res = subprocess.run(["bash", "setup.sh"], env=env, cwd=repo,
                                     stdin=subprocess.DEVNULL, capture_output=True, text=True)
                self.assertEqual(res.returncode, 0, res.stderr + res.stdout)
                expected_ran = ["shared"] + [c for c in ("claude", "codex", "agy") if c in present]
                self.assertEqual((repo / "ran.txt").read_text().splitlines(), expected_ran)

                rules_paths = {
                    "claude": home / ".claude/CLAUDE.md",
                    "codex": home / ".codex/AGENTS.md",
                    "agy": home / ".gemini/AGENTS.md",
                }
                for ai, path in rules_paths.items():
                    if ai in present:
                        if ai == "codex":
                            self.assertTrue(path.is_symlink() and path.samefile(repo / "personal-rules.md"))
                        else:
                            self.assertTrue(path.is_file() and not path.is_symlink())
                            self.assertIn("personal-rules.md", path.read_text())
                    else:
                        self.assertFalse(path.exists() or path.is_symlink())
                self.assertEqual((home / ".gemini/config/skills.json").exists(), "agy" in present)
                if "codex" not in present:
                    self.assertFalse((home / ".codex").exists())

                doc = subprocess.run(["bash", "setup.sh", "--doctor"], env=env, cwd=repo,
                                     stdin=subprocess.DEVNULL, capture_output=True, text=True)
                self.assertIn(doc.returncode, (0, 1), doc.stderr)
                self.assertEqual(doc.stderr, "")
                for ai in m.VENDORS:
                    if ai in present:
                        self.assertIn(f"OK {rules_paths[ai]}", doc.stdout)
                        self.assertNotIn(f"Skip missing CLI: {ai}", doc.stdout)
                    else:
                        self.assertIn(f"Skip missing CLI: {ai}", doc.stdout)

    def test_setup_install_clients_option(self):
        with tempfile.TemporaryDirectory() as tmp:
            home, repo, env = self._make_isolated_repo(tmp, present=("claude",))
            shared_list = repo / "install/shared/setup.txt"
            shared_list.write_text(
                shared_list.read_text(encoding="utf-8")
                + "mac: skillshare-sync | command -v agy && command -v claude && ! command -v codex && echo sync >> ran.txt\n",
                encoding="utf-8",
            )

            def run(*args, success=True):
                result = subprocess.run(["bash", "setup.sh", *args], env=env, cwd=repo,
                                        stdin=subprocess.DEVNULL, capture_output=True, text=True)
                self.assertEqual(result.returncode == 0, success, result.stderr + result.stdout)
                return result.stdout

            for dry_args in (
                ("--dry-run", "--install-clients", "claude,agy"),
                ("--install-clients=claude,agy", "--dry-run"),
            ):
                out = run(*dry_args)
                self.assertIn("[dry-run] skip already installed CLI: claude", out)
                self.assertIn("[dry-run] install-client-agy : curl -fsSL https://antigravity.google/cli/install.sh | bash", out)
                self.assertIn(f"Would update {home / '.claude/CLAUDE.md'}", out)
                self.assertIn(f"Would update {home / '.gemini/AGENTS.md'}", out)
                self.assertIn(f"Would update {home / '.gemini/config/skills.json'}", out)
                self.assertIn("Skip missing CLI: codex", out)
                self.assertIn("[dry-run] claude :", out)
                self.assertIn("[dry-run] agy :", out)
                self.assertNotIn("[dry-run] codex :", out)
            self.assertFalse((repo / "ran.txt").exists())
            self.assertFalse((home / ".gemini").exists())
            self.assertFalse((home / ".secondbrain-backups").exists())

            for bad_args in (
                ("--install-clients",),
                ("--install-clients", ""),
                ("--install-clients=claude,",),
                ("--install-clients", "bogus"),
                ("--install-clients", "--dry-run"),
                ("--dry-run", "--install-clients", "bogus"),
                ("--update", "--install-clients", "claude"),
                ("--skip-installs", "--install-clients", "claude"),
                ("--doctor", "--install-clients", "claude"),
                ("--install-clients", "claude", "--install-clients", "agy"),
            ):
                out = run(*bad_args, success=False)
                self.assertNotIn("DRY RUN:", out)

            # Fake curl simulates official AGY install without network access; claude is already present.
            fake_curl = home / "curl"
            fake_curl.write_text(
                "#!/bin/sh\n"
                f'echo "$*" >> "{repo}/curl.log"\n'
                'if [ "${FAIL_CURL:-0}" = 1 ]; then exit 22; fi\n'
                "cat <<'EOF'\n"
                "printf '#!/bin/sh\\nexit 0\\n' > \"$HOME/agy\"\n"
                "chmod 700 \"$HOME/agy\"\n"
                "EOF\n"
            )
            fake_curl.chmod(0o700)

            fail_env = dict(env, FAIL_CURL="1")
            failed = subprocess.run(["bash", "setup.sh", "--install-clients", "claude,agy"],
                                    env=fail_env, cwd=repo, stdin=subprocess.DEVNULL, capture_output=True, text=True)
            self.assertNotEqual(failed.returncode, 0)
            self.assertFalse((home / "agy").exists())
            self.assertFalse((home / ".gemini").exists())
            (repo / "ran.txt").unlink()
            (repo / "curl.log").unlink()

            out = run("--install-clients", "claude,agy")
            self.assertIn("Skip already installed CLI: claude", out)
            self.assertEqual((repo / "curl.log").read_text().splitlines(),
                             ["-fsSL https://antigravity.google/cli/install.sh"])
            self.assertEqual((repo / "ran.txt").read_text().splitlines(), ["shared", "sync", "claude", "agy"])
            self.assertTrue((home / ".claude/CLAUDE.md").is_file())
            self.assertTrue((home / ".gemini/AGENTS.md").is_file())
            self.assertTrue((home / ".gemini/config/skills.json").is_file())
            self.assertFalse((home / ".codex").exists())

            # Re-running avoids reinstalling claude and agy.
            (repo / "ran.txt").unlink()
            out2 = run("--install-clients", "claude,agy")
            self.assertIn("Skip already installed CLI: claude", out2)
            self.assertIn("Skip already installed CLI: agy", out2)
            self.assertEqual((repo / "curl.log").read_text().splitlines(),
                             ["-fsSL https://antigravity.google/cli/install.sh"])

        # Codex installs via npm only after shared setup provides node/npm.
        with tempfile.TemporaryDirectory() as tmp:
            home, repo, env = self._make_isolated_repo(tmp, present=())
            installer = repo / "install-node.sh"
            installer.write_text(
                "#!/bin/sh\n"
                "echo shared >> ran.txt\n"
                "printf '#!/bin/sh\\nexit 0\\n' > \"$HOME/node\"\n"
                "chmod 700 \"$HOME/node\"\n"
                "cat <<'EOF' > \"$HOME/npm\"\n"
                "#!/bin/sh\n"
                f'echo "$*" >> "{repo}/npm.log"\n'
                "printf '#!/bin/sh\\nexit 0\\n' > \"$HOME/codex\"\n"
                "chmod 700 \"$HOME/codex\"\n"
                "EOF\n"
                "chmod 700 \"$HOME/npm\"\n"
            )
            (repo / "install/shared/setup.txt").write_text('shared | sh "$repo/install-node.sh"\n')
            res = subprocess.run(["bash", "setup.sh", "--install-clients", "codex"],
                                 env=env, cwd=repo, stdin=subprocess.DEVNULL, capture_output=True, text=True)
            self.assertEqual(res.returncode, 0, res.stderr + res.stdout)
            self.assertEqual((repo / "npm.log").read_text().splitlines(), ["install -g @openai/codex"])
            self.assertEqual((repo / "ran.txt").read_text().splitlines(), ["shared", "codex"])
            self.assertTrue((home / ".codex/AGENTS.md").is_symlink())
            self.assertFalse((home / ".claude").exists())
            self.assertFalse((home / ".gemini").exists())

    def test_setup_only_and_progress_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            home, repo, env = self._make_isolated_repo(tmp, present=("claude",))
            (repo / "install/shared/setup.txt").write_text(
                "first | echo first >> ran.txt\n"
                "second | echo second >> ran.txt\n"
                "update: second | echo second-up >> ran.txt\n",
                encoding="utf-8",
            )

            def run(*args, success=True):
                result = subprocess.run(["bash", "setup.sh", *args], env=env, cwd=repo,
                                        stdin=subprocess.DEVNULL, capture_output=True, text=True)
                self.assertEqual(result.returncode == 0, success, result.stderr + result.stdout)
                return result.stdout

            out = run("--only", "second")
            self.assertEqual((repo / "ran.txt").read_text().splitlines(), ["second"])
            self.assertIn("== [1/1] second (", out)
            self.assertIn("✓ [1/1] second (", out)
            self.assertFalse((home / ".claude/CLAUDE.md").exists())

            (repo / "ran.txt").unlink()
            out_up = run("--update", "--only=second")
            self.assertEqual((repo / "ran.txt").read_text().splitlines(), ["second-up"])
            self.assertIn("== [1/1] second (", out_up)

            dry = run("--dry-run", "--only", "first,claude")
            self.assertIn("[dry-run] first :", dry)
            self.assertIn("[dry-run] claude :", dry)
            self.assertNotIn("[dry-run] second :", dry)

            for bad_args in (
                ("--only",),
                ("--only", ""),
                ("--only=first,",),
                ("--only", "missing-item"),
                ("--only", "first", "--only", "second"),
                ("--only", "first", "--skip-installs"),
                ("--only", "first", "--install-clients", "claude"),
            ):
                run(*bad_args, success=False)

    def test_update_skillshare_plugins_only_updates_available(self):
        calls = []

        def fake_runner(cmd, **kwargs):
            calls.append(cmd)
            if cmd[:3] == ["skillshare", "plugin", "check"]:
                payload = {
                    "changes": [
                        {"name": "caveman", "target": "codex", "action": "noop"},
                        {"name": "pstack", "target": "codex", "action": "update-available"},
                        {"name": "pstack", "target": "antigravity-cli", "action": "update-available"},
                        {"name": "watch", "target": "claude", "action": "native-check"},
                        {"name": "impeccable", "target": "codex", "action": "update-available"},
                    ]
                }
                return subprocess.CompletedProcess(cmd, 0, stdout=json.dumps(payload), stderr="")
            return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

        self.assertEqual(m.update_skillshare_plugins(runner=fake_runner), 0)
        self.assertEqual(calls, [
            ["skillshare", "plugin", "check", "-g", "--json"],
            ["skillshare", "plugin", "update", "pstack", "-g", "--no-tui"],
            ["skillshare", "plugin", "update", "impeccable", "-g", "--no-tui"],
        ])

        noop_calls = []

        def noop_runner(cmd, **kwargs):
            noop_calls.append(cmd)
            return subprocess.CompletedProcess(cmd, 0, stdout=json.dumps({"changes": [{"name": "caveman", "action": "noop"}]}), stderr="")

        self.assertEqual(m.update_skillshare_plugins(runner=noop_runner), 0)
        self.assertEqual(noop_calls, [["skillshare", "plugin", "check", "-g", "--json"]])
