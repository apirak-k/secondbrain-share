---
name: fix-layout
description: Decode and understand text typed on the wrong keyboard layout between Thai (Kedmanee) and English (US QWERTY), in both directions (for example, `l;ylfu8iy[` -> `สวัสดีครับ` or `้ำสสน` -> `hello`). Use this skill whenever the user sends unreadable Latin or Thai gibberish that looks like accidental wrong-layout typing, mixes normal text with a wrong-layout word/sentence, or asks to convert/fix wrong-layout text so they do not have to retype it.
---

# Fix Wrong Keyboard Layout (Thai Kedmanee <-> US QWERTY)

When a user forgets to switch between Thai and English keyboard layouts, they get unreadable text like `l;ylfu8iy[` (meant `สวัสดีครับ`) or `้ำสสน` (meant `hello`). Do not ask them to retype it.

## Always Use the Bundled Script

Do not convert Kedmanee <-> QWERTY from memory — LLMs frequently miss shifted keys, vowels, and punctuation positions. Run `scripts/convert_layout.py` (standard library Python 3, works on Mac and Windows) relative to this skill folder:

```bash
python3 <skill-dir>/scripts/convert_layout.py --json "<text>"
```

On Windows, use `python` if `python3` is not available.

Useful flags:
- `-d en2th` — force English-typed-as-Thai (`l;ylfu8iy[` -> `สวัสดีครับ`)
- `-d th2en` — force Thai-typed-as-English (`้ำสสน` -> `hello`)
- `-d auto` (default) — pick direction automatically from Thai vs Latin letter counts
- `--json` — return `{"direction": ..., "input": ..., "output": ...}`

If the message is **mixed** (normal text plus one wrong-layout token or phrase), pass only the garbled span to `convert_layout.py` so real English/Thai words stay untouched.

## How to Respond

1. **If the decoded text is a question, request, or command:**
   - Show the decoded meaning in one short line: `หมายถึง: "<decoded>"` (or `Meant: "<decoded>"` if the decoded text is English).
   - Immediately answer or carry out what they meant. Do not stop at translation and do not ask them to retype it.
2. **If the user only asked to convert/fix a pasted snippet:**
   - Return the converted text cleanly (and nothing extra unless a character looks ambiguous).
3. **If the converted output still looks garbled:**
   - Try the opposite direction (`-d th2en` or `-d en2th`) once before saying you could not decode it.

## Examples

- User sends: `l;ylfu8iy[ ;yoouhgxHopy'w' [vdsojvp`
  - Run script -> `สวัสดีครับ วันนี้เป็นยังไง บอกหน่อย`
  - Reply with one line showing what was decoded, then answer normally in Thai.
- User sends: `้ำสสน ช่วยเช็ก เระ หะฟะีห ให้หน่อย`
  - Convert only the garbled spans (`้ำสสน` -> `hello`, `เระ หะฟะีห` -> `git status`).
  - Run the check and reply normally without making the user retype anything.
