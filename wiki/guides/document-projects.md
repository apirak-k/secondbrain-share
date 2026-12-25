# Document projects

Folder rules for any report, thesis, competition entry, internship paper or form. Read this when starting or tidying a document project. It is not loaded every session; `personal-rules.md` only points here.

Use the same status names in every project. Do not invent new ones.

| Folder | What it holds | Edited? |
|---|---|---|
| `working/` | The file being edited now. One master per document. | Yes, only here |
| `submitted/` | What was sent or is ready to send. Made from the master. | Never by hand |
| `submitted/signed/` | Signed or stamped copies. Keep them out of git. The unsigned source stays in `working/`. | Never |
| `reference/` | Rules, templates, forms and originals. | Never |
| `old/` | Superseded versions. Only a replaced file moves here. | Never |
| `assets/` | Images, diagrams, scripts. Only if needed. | When making a figure |
| `data/` | Datasets. Only if needed. | Rarely |

## Handing off (any project)
Goal: clone on any device, open with any AI, and continue without being told again.
- Before stopping, update status and next steps in the project's own files.
- Keep everything needed to continue inside the repo, not in temp folders or one AI's memory.
- Do not tie it to one AI, device or path.
- Commit, then push when the user says so; say what is not pushed.

## Root files
- `AGENTS.md` in every project: rules and current status.
- `HANDOFF.md` and `DECISIONS_LOG.md` only for long projects.
- Several related projects in one parent folder share one short `AGENTS.md` at the parent: a map of the projects, how data flows between them, and shared confidentiality rules. Each project's `AGENTS.md` starts with "also read `../AGENTS.md`".

## Working with the AI on a Word file
1. The user saves and closes Word.
2. The AI commits the current state, edits, verifies, and commits again.
3. The AI never edits the master. It edits a copy next to it (`… (AI draft)`), says what changed, and the user reviews it. Accepted: the draft replaces the master (the old master stays in git). Rejected: throw the draft away.
4. The AI's scratch files (page renders, test PDFs) stay outside the project.
5. The submitted copy (for example all-black text) is generated from the master, never edited by hand.

## Data
- Raw data stays with its source. The formatted dataset lives in the project that uses it.
- Confidential data never leaves the machine and is not committed.

## Before moving or deleting files
Commit the current state and list what will move. Delete only after the user confirms.

## Your projects
Adapt these rules to your own report, thesis or competition folders.
