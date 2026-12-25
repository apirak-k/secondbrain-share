# Agent instructions

My personal rules (every project) reach you through your global instructions file, which setup creates; they live in `personal-rules.md`. This file holds only what applies inside this repo, for every AI agent.

- Work on `main` only; no branches. `git pull` before work; commit after, push only when I say so. On a merge conflict, stop and tell me.
- This is a copy of a shared repo. When I ask to update it, follow "Get updates" in `README.md`: setup changes `install/shared/skillshare/skills/.metadata.json`, so restore that file before pulling and never commit it. Never push to the shared repo; keep the `no-push` setting unless I give you my own private repo.
- When resuming repo work, check the repo status in `notes/handoff.md` against Git. After a milestone, refresh that section with what changed, what was tested and what comes next. Keep personal notes separate and private settings out of Git.
- To change the wiki or `raw/`, read `wiki/schema.md` first.
- Keep all machine-setup files under `install/` (`shared/`, `claude/`, `codex/`, `agy/`), never outside it. Exception: Obsidian vault settings and community plugins live in `.obsidian/`.

Lines here that name Claude Code tools or hooks apply only to Claude Code; the rest applies to every agent.

## Skills

- Skills are folders with a `SKILL.md`. Read the `SKILL.md` and follow it.
- Shared skills live in `~/.agents/skills/` and sync through `skillshare` (`install/shared/skillshare/`). Claude installs native plugins from `install/claude/setup.txt` and imports shared ones into Skillshare for updates.
- `wiki/tools.md` lists every kept tool, which AI it belongs to and what it is for.
- Some skills call a program (for example `graphify`). `install/shared/setup.txt` and `install/claude/setup.txt` install those programs; if a command is not found, run the setup script (`setup.sh` on Mac, `setup.ps1` on Windows) instead of guessing.

## Add, update or remove a tool

- **Where it goes:** use `skillshare` (`install/shared/skillshare/`) for shared external and local skills/plugins; keep Claude mods native (local in `local-mods` under `install/claude/local/mods/`, external in `install/claude/setup.txt`) and other client-specific tools or app-managed integrations native in `install/<client>/`. Keep one owner per tool and keep clients independent and optional (no client may depend on another's folder or presence).
- **Add:** plugin -> `skillshare plugin add OWNER/REPO --plugin NAME --target codex --target antigravity-cli -g --no-tui` (when supported, add Claude native install and `skillshare plugin import NAME@MARKET --from claude --name NAME -g --no-tui` in `install/claude/setup.txt`); plain skill -> `skillshare install OWNER/REPO/PATH -g`, include Claude if its plugin does not already supply the skill, then `skillshare sync -g`; local shared skill -> create `install/shared/skillshare/skills/local/NAME/SKILL.md` and run `skillshare sync -g`; non-skillshare or single-AI item -> add line(s) to that `setup.txt` with `update:` and `remove:` and run setup. Add a row in `wiki/tools.md`.
- **Update:** run `bash setup.sh --update` (Mac) or `.\setup.ps1 -Update` (Windows) (upgrades Skillshare CLI before content updates).
- **Remove:** preview shared plugin removal with `--dry-run` and retire matching Claude bootstrap lines with the package (`skillshare plugin remove NAME -g --no-tui`). For plain skills, run `skillshare uninstall NAME -g` then `skillshare sync -g`; for local skills, delete the folder in Git and run `skillshare sync -g`. For `setup.txt`, preview with `bash setup.sh --remove NAME` (`.\setup.ps1 -Remove NAME`), then repeat with `--apply` (`-Apply`).
- **After:** run the tests in `install/scripts` and Doctor (`--doctor` / `-Doctor`).
