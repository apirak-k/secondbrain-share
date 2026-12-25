#!/usr/bin/env python3
"""Convert text accidentally typed on the wrong keyboard layout (US QWERTY <-> Thai Kedmanee)."""

from __future__ import annotations

import argparse
import json
import sys

# Complete US QWERTY -> Thai Kedmanee mapping (unshifted and shifted).
EN_TO_TH_PAIRS = [
    # Number row (unshifted)
    ("1", "ๅ"),
    ("2", "/"),
    ("3", "-"),
    ("4", "ภ"),
    ("5", "ถ"),
    ("6", "ุ"),
    ("7", "ึ"),
    ("8", "ค"),
    ("9", "ต"),
    ("0", "จ"),
    ("-", "ข"),
    ("=", "ช"),
    # Number row (shifted)
    ("!", "+"),
    ("@", "๑"),
    ("#", "๒"),
    ("$", "๓"),
    ("%", "๔"),
    ("^", "ู"),
    ("&", "฿"),
    ("*", "๕"),
    ("(", "๖"),
    (")", "๗"),
    ("_", "๘"),
    ("+", "๙"),
    # Top row (unshifted)
    ("q", "ๆ"),
    ("w", "ไ"),
    ("e", "ำ"),
    ("r", "พ"),
    ("t", "ะ"),
    ("y", "ั"),
    ("u", "ี"),
    ("i", "ร"),
    ("o", "น"),
    ("p", "ย"),
    ("[", "บ"),
    ("]", "ล"),
    ("\\", "ฃ"),
    # Top row (shifted)
    ("Q", "๐"),
    ("W", '"'),
    ("E", "ฎ"),
    ("R", "ฑ"),
    ("T", "ธ"),
    ("Y", "ํ"),
    ("U", "๊"),
    ("I", "ณ"),
    ("O", "ฯ"),
    ("P", "ญ"),
    ("{", "ฐ"),
    ("}", ","),
    ("|", "ฅ"),
    # Home row (unshifted)
    ("a", "ฟ"),
    ("s", "ห"),
    ("d", "ก"),
    ("f", "ด"),
    ("g", "เ"),
    ("h", "้"),
    ("j", "่"),
    ("k", "า"),
    ("l", "ส"),
    (";", "ว"),
    ("'", "ง"),
    # Home row (shifted)
    ("A", "ฤ"),
    ("S", "ฆ"),
    ("D", "ฏ"),
    ("F", "โ"),
    ("G", "ฌ"),
    ("H", "็"),
    ("J", "๋"),
    ("K", "ษ"),
    ("L", "ศ"),
    (":", "ซ"),
    ('"', "."),
    # Bottom row (unshifted)
    ("z", "ผ"),
    ("x", "ป"),
    ("c", "แ"),
    ("v", "อ"),
    ("b", "ิ"),
    ("n", "ื"),
    ("m", "ท"),
    (",", "ม"),
    (".", "ใ"),
    ("/", "ฝ"),
    # Bottom row (shifted)
    ("Z", "("),
    ("X", ")"),
    ("C", "ฉ"),
    ("V", "ฮ"),
    ("B", "ฺ"),
    ("N", "์"),
    ("M", "?"),
    ("<", "ฒ"),
    (">", "ฬ"),
    ("?", "ฦ"),
]

EN_TO_TH = dict(EN_TO_TH_PAIRS)
TH_TO_EN = {th: en for en, th in EN_TO_TH_PAIRS}

# Characters that appear on both layouts; only convert them in th2en when
# adjacent to Thai script or in explicit th2en mode.
AMBIGUOUS_TH_PUNCT = {c for c in TH_TO_EN if not ("\u0e00" <= c <= "\u0e7f")}


def is_thai(ch: str) -> bool:
    return "\u0e00" <= ch <= "\u0e7f"


def is_ascii_letter(ch: str) -> bool:
    return ("a" <= ch <= "z") or ("A" <= ch <= "Z")


def detect_direction(text: str) -> str:
    thai_count = sum(1 for ch in text if is_thai(ch))
    latin_count = sum(1 for ch in text if is_ascii_letter(ch))
    if thai_count > latin_count:
        return "th2en"
    return "en2th"


def convert_en_to_th(text: str) -> str:
    return "".join(EN_TO_TH.get(ch, ch) for ch in text)


def convert_th_to_en(text: str) -> str:
    out: list[str] = []
    n = len(text)
    for i, ch in enumerate(text):
        if is_thai(ch):
            out.append(TH_TO_EN.get(ch, ch))
        elif ch in AMBIGUOUS_TH_PUNCT:
            prev_thai = i > 0 and is_thai(text[i - 1])
            next_thai = i + 1 < n and is_thai(text[i + 1])
            if prev_thai or next_thai:
                out.append(TH_TO_EN[ch])
            else:
                out.append(ch)
        else:
            out.append(ch)
    return "".join(out)


def convert(text: str, direction: str = "auto") -> tuple[str, str]:
    resolved = detect_direction(text) if direction == "auto" else direction
    if resolved == "en2th":
        return convert_en_to_th(text), resolved
    if resolved == "th2en":
        return convert_th_to_en(text), resolved
    raise ValueError(f"Unsupported direction: {direction}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Convert wrong-layout text between US QWERTY and Thai Kedmanee."
    )
    parser.add_argument(
        "text",
        nargs="?",
        help="Text to convert. If omitted, reads from stdin.",
    )
    parser.add_argument(
        "-d",
        "--direction",
        choices=["auto", "en2th", "th2en"],
        default="auto",
        help="Conversion direction (default: auto).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print structured JSON output.",
    )
    args = parser.parse_args(argv)

    # Windows may default to a code page without Thai, such as cp1252.
    sys.stdout.reconfigure(encoding="utf-8")
    if args.text is None:
        sys.stdin.reconfigure(encoding="utf-8")

    source = args.text if args.text is not None else sys.stdin.read()
    converted, used_direction = convert(source, args.direction)

    if args.json:
        print(
            json.dumps(
                {
                    "direction": used_direction,
                    "input": source,
                    "output": converted,
                },
                ensure_ascii=False,
            )
        )
    else:
        print(converted)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
