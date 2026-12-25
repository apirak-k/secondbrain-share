# Wiki rules

How the AI keeps this vault. Read this before changing anything in `wiki/` or `raw/`. Paths are relative to the repo root (the folder holding `AGENTS.md`).

Pattern: Karpathy's LLM Wiki. Three layers: sources in `raw/`, pages in `wiki/`, and these rules.

## Layout

- `raw/`: sources. Read only; never edit. Large originals go to Google Drive with a link in `raw/`.
- `wiki/`: written by the AI, linked with `[[...]]`: `index.md`, `tools.md`, `log.md`, `schema.md`, `sources/` (one summary per source), and `guides/`.
- [[tools]] is hand-kept by the AI from the install lists (`install/*/setup.txt`) and the Skillshare definitions under `install/shared/skillshare/` (`config.yaml`, `skills/.metadata.json`, and `skills/local/`). Skill descriptions live in the skills themselves; do not copy them. A skill declaring `disable-model-invocation: true` is user only: recommend its command and leave running it to the owner.
- `wiki/index.md` lists every page and note with a link and a one-line summary, grouped by type. Update it on every change.
- `wiki/guides/`: established procedures. Keep open decisions clearly marked.
- `notes/`: personal notes and ongoing work. Notes can stay indefinitely. Suggest useful wiki summaries and ask before moving, merging or deleting personal notes.
- `artifacts/`: saved outputs. Link large files on Google Drive from the relevant page. Never commit private settings.
- `wiki/log.md` is append-only. Use `## YYYY-MM-DD · Ingest · Title` followed by one detail line without wikilinks. Choose Ingest, Query, Lint, Create, Check or Update according to the action.

## Adding, changing or removing tools

- Follow "Add, update or remove a tool" in `AGENTS.md` for tool ownership and placement (including local mods and skills). Every change also updates its row in [[tools]].
- Local Claude Code mod (self-made, or from a zip, with no repo of its own): put its folder in `install/claude/local/mods/<name>/`, add an entry to `install/claude/local/mods/.claude-plugin/marketplace.json`, and add a `mod-local-<name> | claude plugin install <name>@local-mods` line to `install/claude/setup.txt` (start with `mac:` if it only works on Mac). Add its row to [[tools]] under Claude mods ("Kept in this repo").

## Operations

- Ingest ("keep this" + link or file): save the source in `raw/` (or put a large original on Google Drive with a link in `raw/`), tell the owner the key takeaways, write `wiki/sources/<name>.md`, update related pages, then update [[index]] and [[log]].
- Query: read `wiki/index.md` first, answer from the wiki with the pages named. If the answer is worth keeping (a comparison, an analysis), ask first; file it as a page and log it only after the owner says yes.
- Lint ("check the wiki"): check `tools.md` against the setup lists and Skillshare definitions above, broken links, pages missing from the index, orphan pages with no inbound link, contradictions, claims a newer source replaced, concepts mentioned without a page. Fix the safe ones, list the rest, log the pass.
- Picking a tool: read [[index]], then [[tools]]. Use a skill that clearly fits and is safe, and say which in one line. Ask first when it carries risk or cost. Never run user-only ones.
