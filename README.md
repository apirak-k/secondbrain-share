# Second Brain

Claude Code, Codex and Antigravity CLI (agy) share [personal rules](personal-rules.md) and this Obsidian vault. Start at the [wiki](wiki/index.md) to find a tool or resume work.

## Start here

You need Git and at least one of Claude Code, Codex or agy. You do not need all three: setup configures only the CLIs it finds. Run setup again after adding another one.

| You have | You get |
|---|---|
| Any one CLI | Your rules in every project, this vault, the shared skills and the shared programs (documents, diagrams, video, web reading) |
| Claude Code | Everything above, plus the Claude plugins and the mods (side panels, themes, usage band) |
| Codex or agy | Everything above except the mods, with the shared plugins in that app |

Full setup installs many programs. Allow at least an hour and about 10 GB of free space, on a stable connection.

### New here

1. Use the link your friend shared. This template is public, so cloning it requires no invitation. Keep personal notes in your own copy.
2. In the folder that will hold it for good (for example your home folder), run:

```sh
git clone https://github.com/apirak-k/secondbrain-share.git
```

3. Open your AI in the new `secondbrain-share` folder and paste:

```text
Read README.md and set this up for me on this computer. First run: git remote set-url --push origin no-push
Then preview setup, tell me in short what it will install, and run it after I say yes. If setup needs my password or a normal terminal, give me the exact command to run. At the end run Doctor, then ask me how I want my AI to work and write that into personal-rules.md.
```

### You have an older version

Do not pull into the old folder: the layout changed too much. Keep the old folder until the new one works. Follow steps 1 and 2 above (use a different folder name if `secondbrain-share` is taken: add the name after the clone address), open your AI in the **new** folder and paste:

```text
Read README.md and move me from my older version to this folder. Ask me where the old folder is and do not change or delete anything in it. First run here: git remote set-url --push origin no-push
Copy over only what I wrote myself: my own rules into personal-rules.md, my notes into notes/, my own sources and wiki pages. Show me the list before copying. Then preview setup, run it after I say yes, and run Doctor. Finally list the tools from the old version that this one no longer uses (compare the old install/repositories.txt with install/*/setup.txt) and ask me before removing any.
```

On Windows, run `setup.ps1` yourself in a normal PowerShell window, not through the Claude app (see [Windows notes](#windows-notes)).

### Get updates

Open your AI in this folder and paste:

```text
Update my second brain: commit my own changes (not install/), run "git restore install/shared/skillshare/skills/.metadata.json", then "git pull --no-rebase", then run setup again and Doctor. If the pull conflicts, keep my rules and notes and ask me about the rest.
```

This installs new tools but keeps the installed versions. To upgrade them too, run `bash setup.sh --update` (Mac) or `.\setup.ps1 -Update` (Windows).

If the pull says `refusing to merge unrelated histories`, your copy is from before the history was reset on 2026-12-25. Do not force it and do not clone again. Open your AI in this folder and paste:

```text
The shared repo's history was reset. Move my copy onto it in place, without reset --hard, git clean or force. Restore install/shared/skillshare/skills/.metadata.json and commit my own changes (not install/). Fetch, then run "git rebase --onto origin/main OLD main", where OLD is the last commit in my history that came from the shared repo (origin/main before the fetch, or origin/main@{1} if it was already fetched). If there is a conflict, stop and ask me. Then tell me how to run setup again and Doctor.
```

### Your notes stay yours

The `no-push` setting redirects pushes to `origin` away from the public template. Check the destination before sharing anything. Do not change it back. To back up your notes, create your own **private** GitHub repo and point pushes at it; pulls still come from the shared repo:

```sh
git remote set-url --push origin https://github.com/YOUR-NAME/YOUR-REPO.git
```

### If a download fails

Use a stable connection: some tools come from very large repos. If setup stops at `skillshare-sync` with `git timed out`, run setup again; it continues from there.

If it reports `Installed ... skills, 2 failed`, setup carries on but a later run will not retry those skills, because Skillshare drops them from its list. Restore the list, then run setup again (`setup.ps1` on Windows):

```sh
git restore install/shared/skillshare/skills/.metadata.json
bash setup.sh
```

## Layout

```text
secondbrain/
|-- Home.base             # Obsidian dashboard
|-- personal-rules.md     # Shared rules for all AI CLIs
|-- AGENTS.md             # Repo-specific agent instructions
|-- setup.sh / setup.ps1  # Machine setup, updates, and maintenance
|-- wiki/                 # AI-maintained knowledge base (start at index.md)
|   |-- sources/          # Summaries of ingested sources
|   `-- guides/           # Permanent guides
|-- raw/                  # Read-only source material
|-- notes/                # Personal notes and ongoing work
|-- artifacts/            # Generated outputs
|-- install/              # Setup lists, Skillshare config, local mods, tests
`-- .obsidian/            # Obsidian vault settings and plugins
```

## Set up a machine

1. Install Git and any AI CLIs you already want (or let setup install missing CLIs in step 3). Open a new terminal. On Windows install Node.js 22.23.4+, 24.22.1+ or 26.12.1+ (avoid 23 and 25 for REA). Existing settings need Python 3.8+ for backups.
2. Clone this repo, block pushing to it, and enter its folder.

```sh
git clone https://github.com/apirak-k/secondbrain-share.git
cd secondbrain-share
git remote set-url --push origin no-push
```

3. Preview first with `--dry-run` (Mac) or `-DryRun` (Windows PowerShell), including when installing clients. By default, full setup runs the [shared list](install/shared/setup.txt) and configures only the CLIs already installed. To explicitly install missing CLIs (`claude`, `codex`, `agy`), pass `--install-clients` or `-InstallClients` (CLIs only — desktop apps such as Claude Desktop, Codex app or Antigravity desktop stay separate). Setup installs missing programs, browser binaries and plugins without upgrading installed versions; only `--update` / `-Update` upgrades them (including the Skillshare CLI). Use `--skip-installs` / `-SkipInstalls` for rules and skill paths only.

| Action | Mac | Windows PowerShell |
|---|---|---|
| Preview | `bash setup.sh --dry-run` | `powershell -ExecutionPolicy Bypass -File setup.ps1 -DryRun` |
| Rules and skill paths only | `bash setup.sh --skip-installs` | `powershell -ExecutionPolicy Bypass -File setup.ps1 -SkipInstalls` |
| Full setup (installed CLIs) | `bash setup.sh` | `powershell -ExecutionPolicy Bypass -File setup.ps1` |
| Install missing CLIs + setup | `bash setup.sh --install-clients claude,agy` | `powershell -ExecutionPolicy Bypass -File setup.ps1 -InstallClients claude,agy` |
| Preview updates | `bash setup.sh --update --dry-run` | `powershell -ExecutionPolicy Bypass -File setup.ps1 -Update -DryRun` |
| Update tools | `bash setup.sh --update` | `powershell -ExecutionPolicy Bypass -File setup.ps1 -Update` |
| Preview removing a tool | `bash setup.sh --remove NAME` | `powershell -ExecutionPolicy Bypass -File setup.ps1 -Remove NAME` |
| Remove a tool | `bash setup.sh --remove NAME --apply` | `powershell -ExecutionPolicy Bypass -File setup.ps1 -Remove NAME -Apply` |

4. Sign in to any newly installed CLI (setup does not handle login). Restart each CLI in a different project and ask "What are my personal rules?" Compare with the source file. Check that a shared skill appears once.
5. Sign in to connectors such as Notion and Figma in each app. Open the repo as an Obsidian vault. Review community plugins before enabling them.

## Update or remove

- Pull with `git pull --no-rebase` (see [Get updates](#get-updates)). After adding a CLI, rerun setup. Antigravity also loads [its skill selection rules](install/agy/rules.md). Only the marked rules block in each global instructions file is managed. Codex's AGENTS.md is a link to `personal-rules.md` when it holds nothing else. Setup recognises legacy pointers and refreshes the path after a move.
- Put common commands in [shared/setup.txt](install/shared/setup.txt) and Claude plugins and mods in [claude/setup.txt](install/claude/setup.txt). `install/codex/setup.txt` and `install/agy/setup.txt` use the same `name | command` format with optional `mac:` or `win:` prefixes. Put upgrading or removing commands on their own lines with `update:` or `remove:` after that prefix. Use the [wiki rules](wiki/schema.md) when updating [the tool catalog](wiki/tools.md) or adding local Claude mods.
- Setup registers `~/.agents/skills` for agy (plus `<repo>/install/shared/skillshare/skills` dynamically on Windows, where agy skips directory junctions) and drops a leftover `~/.claude/skills` entry from `~/.gemini/config/skills.json`, if present, so agy does not read Claude's folder too (duplicates). It no longer builds the temporary migrated plugin.
- Preview removal of managed rule blocks with `bash setup.sh --uninstall` or `.\setup.ps1 -Uninstall`. Append `--apply` or `-Apply` after review. Shared tools, plugin registrations, skill folders and user content stay in place. Remove a tool listed in `setup.txt` with `--remove NAME` (`-Remove NAME`), then `--apply` (`-Apply`); for an unlisted Claude plugin, run `claude plugin uninstall NAME`. For Skillshare-managed tools, see [Common changes](#common-changes).

### See and manage shared tools

A **skill** is a folder with a `SKILL.md` file (instructions and optional scripts). A **plugin** is a client-native bundle that can ship skills alongside hooks, slash commands, subagents or UI extensions. [Skillshare](install/shared/skillshare/config.yaml) coordinates shared skills and plugin bindings for Claude Code, Codex and agy from the Git-tracked `install/shared/skillshare/` folder (linked from `~/.config/skillshare` on Mac and `%APPDATA%\skillshare` on Windows).

#### Where each tool belongs

| Kind | Examples | How it is managed | Files on disk |
|---|---|---|---|
| **Shared plain skill** | Humanizer (`humanizer`), your own skill (`skills/local/NAME/SKILL.md`) | Managed in Skillshare. Synced to `~/.agents/skills` (Codex + agy) and linked to `~/.claude/skills` only if matched by Claude's `include` list (`"local__*"` is pre-included). | **One source of truth** in `install/shared/skillshare/skills/`, linked into targets. |
| **Shared native plugin** | Superpowers (`superpowers`) | Bound per client in Skillshare `config.yaml`. Skillshare installs native plugins for Codex and agy. On each new machine, [install/claude/setup.txt](install/claude/setup.txt) installs Claude's native package first and imports its local ID so Skillshare can update it (imports from another machine are skipped until then). | **Separate files per client** in each CLI's own native plugin store. |
| **App-only item** | Claude mods, agy settings & connectors | Stays native outside Skillshare: external Claude mods in [install/claude/setup.txt](install/claude/setup.txt), repo-hosted mods in `local-mods` under `install/claude/local/mods/`, and client settings, connectors and auth inside each app. | **Owned by that app** alone. |

- **Capability & version differences:** Even when the same tool exists across Claude, Codex and agy, capabilities (hooks, slash commands, subagents, built-in plugins), versions and packaging can differ—for example, Claude runs `document-skills`, `example-skills`, `hallmark`, `hyperframes` and `taste-skill` as native plugins while Codex and agy get selected plain skills, and Claude keeps its own Graphify variant.
- **Avoid duplicate skills per client:** Never install the same skill as both a native plugin and a plain-skill link for one client. Check Claude's `include` list before adding a plain skill, keep target paths portable (`~/`), keep agy reading `~/.agents/skills` only, and use `--skill-client shared` for `rea-agents` on agy.
- **Program-managed tools & notes:** [Shared setup](install/shared/setup.txt) installs Browser Use, Agent Reach and Graphify through their own installers and Archify via its skill endpoint; `rea-agents` registers the REA MCP server and version-matched skill across Claude, [Codex](install/codex/setup.txt) and [agy](install/agy/setup.txt). Video Shotcraft is set up for local production only (its upstream GitHub showcase publishing workflow is separate and outside setup). Keep reading material in the knowledge base—a source link alone is never an installation request.

#### Reading the Skillshare dashboard

The local dashboard (`skillshare ui -g`) shows only what Skillshare manages:

- **2 targets for 3 apps:** `claude` (`~/.claude/skills`) serves Claude Code; `universal` (`~/.agents/skills`) is shared by Codex and agy.
- **6 Claude vs 37 universal (2026-12-24 snapshot):** Counts change as tools change. On `universal`, 37 is 36 external plain skills plus the local `fix-layout`. On `claude`, 5 external plain skills are linked (`drawio-skill`, `scrapling-official`, `humanizer`, `video-shotcraft`, `ppt-master`) plus `fix-layout` through the `"local__*"` entry in its `include` list.
- **22 packages (2026-12-24 snapshot):** Counts plugin packages under `plugins.packages` in `config.yaml`, not individual bindings (16 cross-client packages plus 6 Claude-only imports). Claude mods, app settings and program-managed tools are not counted here.
- **0 Agents, Hooks, Extras, MCP:** Zero only means Skillshare manages no standalone items of those types here. Those features may still be configured outside Skillshare—in native plugins, program installers (`rea-agents` MCP) or app connectors (Notion, Figma, Canva, Drive).
- **"In sync" vs runtime:** "In sync" on a skill target only confirms its skill links match on disk; plugins are separate. Neither proves a CLI loads them at runtime, has valid logins, or has non-Skillshare tools working.

#### Git, sync, update, UI and checks

- **Git:** Tracks definitions (`config.yaml`, `skills/.metadata.json`, `skills/local/` and `install/*/setup.txt`). Commits stay local; push with owner permission, then pull on other machines. Downloaded external skills and plugin repos are gitignored and fetched on each machine.
- **Sync vs setup:** `skillshare install -g`, `skillshare sync -g` and `skillshare sync plugins -g --no-tui` only fetch missing Skillshare files, refresh skill links and apply plugin bindings without upgrading versions. Normal setup (`bash setup.sh` / `.\setup.ps1`) is broader—it also handles rules, paths, programs and native client installs.
- **Update (`bash setup.sh --update` / `.\setup.ps1 -Update`):** Upgrades the Skillshare CLI first, then updates tools, skills and plugins (run normal setup once first on a machine with the old layout). For Skillshare content only, run `--update --only skillshare-sync` / `-Update -Only skillshare-sync`; for plugins only (skips the skill update), use `skillshare-plugins`. On Windows, avoid running `skillshare install` or `update` by hand: with `core.autocrlf=true` it writes CRLF files that later updates skip as local changes.
- **UI (`skillshare ui -g`):** Inspects and edits Skillshare targets, skills and plugins locally. Changes write to Git-tracked files under `install/shared/skillshare/`; review and commit locally, push with owner permission, then pull elsewhere to share them.
- **Where to check:** Run `skillshare status -g` for skill links, and `skillshare plugin list -g --no-tui` for plugins. Run **Doctor** (`bash setup.sh --doctor` / `.\setup.ps1 -Doctor`, below) for machine health (rules pointers, PATH commands, Claude registry, agy paths, duplicates and broken links). Read [wiki/tools.md](wiki/tools.md) for every kept tool, which client uses it and owner-only commands.

#### Common changes

- **Local skills:** Create `install/shared/skillshare/skills/local/NAME/SKILL.md` and run `skillshare sync -g`. To remove one, delete that folder in Git and run `skillshare sync -g`.
- **Disable a plugin for one target:** Run `skillshare plugin disable NAME --target codex -g --no-tui` (or `--target antigravity-cli`) to deselect it in `config.yaml`; the next `skillshare sync plugins -g --no-tui` uninstalls it from that target (`enable` + `sync plugins` reverses it). Commit locally, push with owner permission, then pull elsewhere to share it. Toggle Claude plugins natively (`claude plugin disable` / `enable` or `/plugin`) instead.
- **Remove everywhere:** Preview a shared plugin with `skillshare plugin remove NAME -g --dry-run --no-tui`, review affected clients before applying, and retire matching Claude install/import lines together so setup cannot bring it back. For an external plain skill, run `skillshare uninstall NAME -g`, then `skillshare sync -g`, and drop obsolete Claude `include` entries. Review every package of a multi-package repo separately.

### Check this machine or recover settings

Run from the repo root with Python 3.8 or newer. Each maintenance command exits before the installers run. In PowerShell use the same execution policy as for setup above.

| Action | Mac | Windows PowerShell |
|---|---|---|
| Check this machine | `bash setup.sh --doctor` | `.\setup.ps1 -Doctor` |
| Save settings now | `bash setup.sh --backup` | `.\setup.ps1 -Backup` |
| Preview a backup by ID | `bash setup.sh --restore ID` | `.\setup.ps1 -Restore ID` |
| Restore after review | `bash setup.sh --restore ID --apply` | `.\setup.ps1 -Restore ID -Apply` |

Doctor compares the local Claude plugin registry with this OS's install list. It also checks selected commands on PATH, the three global rules pointers and agy skill paths. Compare results on both machines at the same Git commit. Extra plugins are informational. Exit 1 means a check needs review or the scan failed. It reports a skill name found twice among the folders one app loads, and broken skill links. Check actual loading in each app before removing anything. Doctor does not measure context usage or check package versions.

Setup automatically saves existing settings before changes. A dry run saves nothing. Existing settings require Python 3.8+ before setup can proceed. A fresh machine with no settings can bootstrap without it.

Backups live in `~/.secondbrain-backups/<ID>/` on each machine. Keep them private. They may contain secrets in plain text. The scope is Claude's CLAUDE.md and settings.json, Codex's AGENTS.md and config.toml, and agy's AGENTS.md and config/skills.json. Skills, plugin files, other configuration and installed programs are outside this backup. Use a separate full backup before uninstalling tools.

Close the affected apps first. Use the same machine and directory overrides as the original backup. Substitute the printed folder name for `ID`. Preview checks all saved files against their checksums. Applying repeats the checks, saves an undo backup, then replaces changed files. Files absent from the original backup are left alone. If a write fails, recovery attempts to roll back files already written. Check any manual recovery warning before retrying.

## Windows notes

- Run `setup.ps1` from a normal PowerShell window, not from inside the Claude app. Programs the app starts write `AppData\Local` files into the app's private folder, and Chromium installed there fails to start, which breaks Scrapling's browser mode.
- Efficient-browser-use installs on Mac only (it shrinks pictures with macOS `sips`). Windows gets the other 8 mods; the token-saving ones among them have not been tested on Windows yet.
- Skillshare `sync plugins` fails on Windows when its config is read through a cross-drive `%APPDATA%\skillshare` junction. `install/shared/setup.txt` points `SKILLSHARE_CONFIG` directly at the repo config and stores plugin state under `%LOCALAPPDATA%\skillshare-state` for that step.
- Setup works around the other Windows quirks (Defender locking `uv` installs, `markitdown` and `sh` not on PATH, `winget --no-upgrade` returning `-1978335135`, external installers clobbering `$repo`, long file paths, Linux-only scripts in the document skills).
