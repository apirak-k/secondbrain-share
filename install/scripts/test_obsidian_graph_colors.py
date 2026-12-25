import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import obsidian_graph_colors  # noqa: E402

SHARED = {"colorGroups": [{"query": "path:wiki/sources", "color": {"a": 1, "rgb": 1}}]}


class GraphColorsTest(unittest.TestCase):
    def setUp(self):
        self.vault = Path(tempfile.mkdtemp())
        (self.vault / ".obsidian").mkdir()
        (self.vault / ".obsidian" / "graph-colors.json").write_text(json.dumps(SHARED), encoding="utf-8")
        self.graph = self.vault / ".obsidian" / "graph.json"

    def test_restores_colors_and_keeps_other_settings(self):
        self.graph.write_text(json.dumps({"colorGroups": [], "scale": 1.7}), encoding="utf-8")
        self.assertTrue(obsidian_graph_colors.apply_colors(self.vault))
        data = json.loads(self.graph.read_text(encoding="utf-8"))
        self.assertEqual(data["colorGroups"], SHARED["colorGroups"])
        self.assertEqual(data["scale"], 1.7)

    def test_creates_graph_json_when_missing(self):
        self.assertTrue(obsidian_graph_colors.apply_colors(self.vault))
        self.assertEqual(json.loads(self.graph.read_text(encoding="utf-8")), SHARED)

    def test_second_run_changes_nothing(self):
        obsidian_graph_colors.apply_colors(self.vault)
        self.assertFalse(obsidian_graph_colors.apply_colors(self.vault))


if __name__ == "__main__":
    unittest.main()
