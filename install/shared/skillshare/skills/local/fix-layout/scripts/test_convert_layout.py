#!/usr/bin/env python3
"""Unit tests for convert_layout.py."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name("convert_layout.py")
sys.path.insert(0, str(SCRIPT.parent))

import convert_layout  # noqa: E402


class ConvertLayoutTests(unittest.TestCase):
    def test_en_to_th_common_phrases(self) -> None:
        cases = [
            ("l;ylfu8iy[", "สวัสดีครับ"),
            ("-v[86I", "ขอบคุณ"),
            ("w,jgxHowi", "ไม่เป็นไร"),
        ]
        for raw, expected in cases:
            out, direction = convert_layout.convert(raw, "auto")
            self.assertEqual(direction, "en2th")
            self.assertEqual(out, expected)

    def test_th_to_en_common_phrases(self) -> None:
        cases = [
            ("้ำสสน", "hello"),
            ("ะำหะ", "test"),
            ("เระ หะฟะีห", "git status"),
        ]
        for raw, expected in cases:
            out, direction = convert_layout.convert(raw, "auto")
            self.assertEqual(direction, "th2en")
            self.assertEqual(out, expected)

    def test_round_trip_all_thai_pairs(self) -> None:
        for en, th in convert_layout.EN_TO_TH_PAIRS:
            self.assertEqual(convert_layout.convert_en_to_th(en), th)
            if convert_layout.is_thai(th):
                self.assertEqual(convert_layout.convert_th_to_en(th), en)

    def test_explicit_direction_and_unmapped_chars(self) -> None:
        out, direction = convert_layout.convert("l;ylfu\n", "en2th")
        self.assertEqual(direction, "en2th")
        self.assertEqual(out, "สวัสดี\n")

    def test_cli_json_output(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--json", "l;ylfu8iy["],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=True,
        )
        data = json.loads(proc.stdout)
        self.assertEqual(data["direction"], "en2th")
        self.assertEqual(data["output"], "สวัสดีครับ")

    def test_cli_uses_utf8_when_console_is_cp1252(self) -> None:
        env = {**os.environ, "PYTHONIOENCODING": "cp1252"}
        for args, stdin, expected in (
            (["l;ylfu8iy["], "", "สวัสดีครับ"),
            ([], "้ำสสน", "hello"),
        ):
            proc = subprocess.run(
                [sys.executable, str(SCRIPT), *args],
                input=stdin,
                capture_output=True,
                encoding="utf-8",
                env=env,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(proc.stdout.strip(), expected)

    def test_text_argument_works_without_stdin(self) -> None:
        code = "import sys, convert_layout; sys.stdin = None; convert_layout.main(['l;ylfu8iy['])"
        proc = subprocess.run(
            [sys.executable, "-c", code], cwd=SCRIPT.parent, capture_output=True, encoding="utf-8"
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stdout.strip(), "สวัสดีครับ")

    def test_ambiguous_punctuation_preserved_when_standalone(self) -> None:
        out, _ = convert_layout.convert("้ำสสน.", "th2en")
        self.assertEqual(out, 'hello"')
        out2, _ = convert_layout.convert("้ำสสน .", "th2en")
        self.assertEqual(out2, "hello .")


if __name__ == "__main__":
    unittest.main()
