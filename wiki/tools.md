# Tools

Check the [shared](../install/shared/setup.txt), [Claude](../install/claude/setup.txt), [Codex](../install/codex/setup.txt) and [agy](../install/agy/setup.txt) setup lists. Check that a tool is available in the current app first. "You" means the owner; for any owner-only command, name it and let the owner run it. Also see [prompts.chat](https://github.com/f/prompts.chat) (prompt library reference).

## Quick use

Slash commands here are owner-only and specific to the client. In ChatGPT, type `@`. If only the plugin appears, select it and name the skill in the message, for example “Use `superpowers:using-superpowers` first.” In Codex CLI or the IDE extension, use `/skills` or type `$` followed by the skill name. See [OpenAI skill invocation](https://developers.openai.com/codex/skills/).

Start with Superpowers for planning and debugging, Ponytail for review, Humanizer for writing and Archify for HTML diagrams.

## Shared by Claude, Codex and agy

[Skillshare](../install/shared/skillshare/config.yaml) manages plugin registrations across the three clients. Claude first installs native plugins from [its list](../install/claude/setup.txt), then imports them into Skillshare. For Anthropic Skills, Hyperframes, Taste and Hallmark, Codex and agy receive the selected plain skills. Claude uses the native packages directly. The [shared list](../install/shared/setup.txt) handles programs and installer-specific skills.

All three main clients (Claude, Codex, agy) share the same core Skillshare toolset globally across every repo; total skill counts differ only because each client also ships its own built-in tools, mods or app connectors. In this setup, OpenCode uses the shared plain skills in `~/.agents/skills` (no client plugins) as an intentional free-model fallback.

### Workflow

| Tool | Use it for | Only the owner can run |
|---|---|---|
| `superpowers` | Strict workflow: think first, plan, tests, debugging, review, parallel agents, verify before done. | |
| `mattpocock-skills` | Debugging, TDD, grilling, specs, tickets, PRs, handoff (needs `jq` for `git-guardrails` hook). | `/mattpocock-skills:` `ask-matt`, `grill-me`, `grill-with-docs`, `handoff`, `implement`, `implement-spec`, `improve-codebase-architecture`, `retro`, `setup-matt-pocock-skills`, `teach`, `to-questionnaire`, `to-spec`, `to-tickets`, `triage`, `wait-what`, `wayfinder` |
| `pstack` | Working principles and tools (swarm, ketchup, arena). | `/pstack:` `swarm`, `ketchup`, `ketchup-video`, `arena`, `architect`, `blast-radius`, `bro`, `in-your-own-words`, `interrogate`, `recall`, `reflect`, `tdd`, `technical-writing`, `unslop`, other `/pstack:*` commands, and every `principle-*` skill |
| `agent-skills` | Software life cycle; the part nothing else covers is production engineering (security, perf, CI/CD, observability, launch, API, migration). | `/agent-skills:` `a11y`, `build`, `code-simplify`, `constraints`, `plan`, `review`, `ship`, `spec`, `test`, `webperf` |
| `planning-with-files` | Keeps plans as files across chats. | `/planning-with-files:` `start`, `plan-goal`, `plan-loop`, `plan-doctor`, `plan-attest` |

### Simpler code

| Tool | Use it for | Only the owner can run |
|---|---|---|
| `andrej-karpathy-skills` | Four rules against common coding mistakes (skill only; `CLAUDE.md` copy unused). | |
| `ponytail` | Smallest complete change mode; plain-English review (`ponytail-review`, `ponytail-audit`). | |

### Replies and tokens

| Tool | Use it for | Only the owner can run |
|---|---|---|
| `caveman` | Terse replies saving tokens (default on); commit, surgical patch, safe refactor. | `/caveman:megacave`, `/caveman:ultracave` |
| `i-have-adhd` | ADHD-friendly, easy-to-scan replies (default off). | `/i-have-adhd:i-have-adhd` |

### Documents

| Tool | Use it for | Only the owner can run |
|---|---|---|
| `document-skills` | Official `docx`, `xlsx`, `pptx`, `pdf` (`anthropics/skills`). Check Python packages, `markitdown` on PATH, LibreOffice, Pandoc for Word, Poppler for previews and OCR for scans. | |
| `example-skills` | Anthropic examples: `doc-coauthoring`, `frontend-design`, `skill-creator`, `mcp-builder` (`anthropics/skills`). Check Python packages, LibreOffice, Pandoc for Word, Poppler for previews and OCR for scans. | |
| `humanizer` | Makes AI text read as human. | |
| `ppt-master` | Native editable PowerPoint (`.pptx`) decks from documents or topics (Python; verify Thai font rendering before final export). | |

### Notes

| Tool | Use it for | Only the owner can run |
|---|---|---|
| `obsidian` | Obsidian Markdown, Bases, Canvas and Defuddle. Enable the built-in CLI once. Avoid the unrelated npm package `obsidian-cli`. Read [[schema]] before wiki edits. | |

### Design

| Tool | Use it for | Only the owner can run |
|---|---|---|
| `ui-ux-pro-max` | UI/UX design, design systems, slides. | |
| `impeccable` | Polishes UI design and reviews finished work. | |
| `taste-skill` | Front-end design (`design-taste-frontend`) and copy (`taste-copywriting`). | |
| `hallmark` | Avoids AI-looking pages; 50 themes, redesign/audit (needs `puppeteer-core`, Chrome). | |

### Diagrams

| Tool | Use it for | Only the owner can run |
|---|---|---|
| `archify` | Interactive HTML diagram page (zoom, dark mode, export, motion) from JSON, checked in a real browser. | |
| `diagram-design` | Editorial diagrams to PNG (Playwright + Chromium); imports Mermaid, PlantUML, draw.io, Excalidraw. | |
| `drawio-skill` | Creates and edits `.drawio` files. | `/drawio-skill` |

### Video

| Tool | Use it for | Only the owner can run |
|---|---|---|
| `hyperframes` | Video from HTML (`hyperframes-cli`, `reverse-any-video`, `style-sampling`; needs `ffmpeg`). | |
| `video-shotcraft` | Shot planning for video (needs `ffmpeg`). Use locally. Skip the upstream GitHub showcase publishing workflow. An update may reset its `workbench/`; link the video project again with `node workbench/scripts/open.mjs <project>`. | |
| `watch` | [Video evidence](https://github.com/bradautomates/claude-video#codex) via plugins in all three clients (`/watch` from `bradautomates/claude-video`): timestamped frames and transcripts via Gemini key or local `ffmpeg` + `yt-dlp`. On-demand local WhisperX (`setup.py --engine local --backend whisperx --detail balanced`) is verified and installed on Apple Silicon Mac; Windows is untested (use `gemini` or `none` on demand). | |
| `lemo-opuscar` | [Code-rendered films](https://github.com/lemomo-ai/lemo-opuscar#install). Claude uses the plugin. Codex and agy share the upstream skill folder. First use downloads the library to `~/lemo-opuscar`. | |
| `pixelfx` | [Pixel effects and sprite sheets](https://github.com/patch-gg/pixelfx/tree/main/skills/pixelfx). Claude uses the plugin. Codex and agy share the upstream skill. Rendering requires a pixelfx checkout and Node 18+. |

### 3D

| Tool | Use it for | Only the owner can run |
|---|---|---|
| `sculta` | [3D parts and objects](https://github.com/wrong-nebula/sculta) from text commands (STL, 3MF, GLB). CLI plus skill, no MCP server. | |

### Web and code

| Tool | Use it for | Only the owner can run |
|---|---|---|
| `agent-reach` | Read-only reader for GitHub, YouTube subtitles, Reddit, X, Bilibili, V2EX and more. | |
| `last30days` | [30-day social and trend research](https://github.com/mvanhorn/last30days-skill) via the Claude plugin or the shared skill for Codex and agy (Reddit, HN, GitHub, Polymarket work with zero config; run `--preflight` and skip private sources). | |
| `browser-use` | Drives your Chrome with your logins (click, forms); built-in browser has no logins. | |
| `scrapling-official` | Try built-in fetch first. For scraping use `extract fetch --ai-targeted` (browser fetching needs patchright Chromium). | |
| `graphify` | Knowledge graphs. One Graphify installation generates Claude instructions for Agent and CLAUDE.md and shared instructions for Task and AGENTS.md. Check the client’s available tools before dispatching parallel work. | |
| `reverse-engineer-anything` | Reverse engineering for compiled, packaged, Electron/JS, JVM and web apps. `rea-agents` registers the MCP server and version-matched skill across Claude, Codex and agy (`--skill-client shared` on agy avoids a duplicate copy). | |
| `fix-layout` | Local shared skill (`install/shared/skillshare/skills/local/fix-layout/`, synced via Skillshare to Claude, Codex and agy) with a Python 3 stdlib converter (`scripts/convert_layout.py`) for wrong-layout Thai Kedmanee ↔ US QWERTY text in both directions. | |

## Claude only: own skills

Add your own `claude.ai`-uploaded skills here (not stored in this repo).

| Tool | Use it for | Only the owner can run |
|---|---|---|
| *(none yet)* | | |

## Claude only: mods

Change Claude Code itself (panels, bands, hooks). Needs 2.1.287+; `mod-*` lines in [install/claude/setup.txt](../install/claude/setup.txt).

### Kept in this repo (`install/claude/local/mods/`, `local-mods`)

| Mod | What it does | Commands | Tokens |
|---|---|---|---|
| `mods` | Switchboard pane for local mods. | `/mods` | free |
| `chat-inventory` | Panel of to-do list, connectors, skills and files used this chat. | `/inventory` | free |
| `efficient-browser-use` | Halves browser screenshot size sent to Claude (Mac only). | `/efficient-browser`, `status`, `full`, `describe` | free; `describe` Haiku/picture |
| `model-router` | Haiku picks subagent model and effort; a named model or effort stays. Uses the newest version Claude Code knows, so keep it updated (2.1.354+ for 5.6). | `/model-router`, `status` | auto (Haiku); cmds free |

### From others

| Mod | What it does | Commands | Tokens |
|---|---|---|---|
| [cache-tax](https://github.com/karanb192/claude-code-mods) | Keeps prompt cache warm; warns before a cold, full-price write. | `/cache-tax`, `/keepwarm` | `/cache-tax` free; `/keepwarm` cache read/ping |
| [savvy-progress](https://github.com/johnnyvizz/claude-kit) | Progress bar and panel of running subagents. | `/agents-info`, `open` | free |
| [skins](https://github.com/hellosverre/claude-skins) | Themes, table/diff cards, usage band (context, 5h, 7d). | `/skin` (`/skin calm`, `off`) | free |
| [filetree](https://github.com/data-goblin/claude-code-filetree) | File tree pane with Git status. | `/filetree` | free (git/grep/watch only) |

### Built in

| Mod | What it does | Commands | Tokens |
|---|---|---|---|
| `you-should-know` | Side agent flagging things you might miss. | none | likely auto, not read |

- **Switch off:** `/mods` for local mods (`Hidden` keeps a mod on without opening its pane). Others ("Always on" in `/mods`) or built in: `claude plugin disable <name>@<marketplace>` (see `claude plugin list`).
- **`/mods` lists 7 of 9:** skips itself and `you-should-know` (built in, no folder on disk).
- **Auto keepwarm:** off by setup on Mac; on Windows turn off in `/config` (left on, pings 3h after a cold write; cache lasts 1h on subscription, 5m on API key).
- **Windows:** 8 of 9 install (`efficient-browser-use` needs macOS `sips`; other token-saving local mods untested on Windows).
- **Options:** `model-router` via `/plugin configure model-router@local-mods`; `cache-tax` (Windows) and `filetree` (start open/closed) in `/config`.
- **Not installed:** Terminal Browser (`curl | bash` installs a separate app; needs kitty graphics).
- **Maintenance:** Never edit the plugin cache directly; change options via `/config` or `/plugin configure`, and check licences before forking.
- **More mods:** [awesome-claude-code-mods](https://github.com/karanb192/awesome-claude-code-mods) (independent catalogue, not Anthropic; lists read/write/run/network access).

## Codex and agy

Codex lists skills by plugin name. In agy, follow [agy rules](../install/agy/rules.md) for name-only skills.

- **Codex:** shared skills and base programs above, plus built-in plugins for documents, PDF, spreadsheets, presentations, browser and computer use.
- **agy:** shared skills and plugins plus app-managed integrations. Keep Canva, Figma, Drive and Notion permissions in agy. No Claude folder dependency.
- **OpenCode:** optional free-model coding CLI (`opencode`). Reads `~/.agents/skills` automatically and uses `~/.config/opencode/AGENTS.md`. Setup links personal rules on Mac and maintains a marked copy on Windows. It preserves private files and edited copies. Legacy unmarked Windows copies need manual review.

## Extra CLIs

Installed via [install/shared/setup.txt](../install/shared/setup.txt) on Mac and Windows:

- **`rtk`:** CLI output proxy reducing token usage by 60–90% (`rtk gain`; inspect hook edits with `rtk init --show` before enabling auto-hooks).
- **`marp-cli` (`marp`):** converts Markdown decks to HTML, PDF, PPTX and images.
- **`cli-anything-hub` (`cli-hub`):** package manager for agent-native desktop app CLIs (`cli-hub install <app>` on demand).
- **`yt-dlp`:** local video/audio downloader used by `watch` (`claude-video`) in `--engine local` mode.
- **`opencode`:** standalone coding CLI with built-in free models (no account or API key required).
