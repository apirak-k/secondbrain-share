"""Put the shared graph colors into this machine's .obsidian/graph.json (run by setup).

Obsidian rewrites graph.json (zoom, panel state, and sometimes the colors), so Git no longer
tracks it. The colors live in .obsidian/graph-colors.json, which Obsidian does not touch.
Everything else in graph.json is left as Obsidian wrote it.
"""
import json
import sys
from pathlib import Path


def apply_colors(vault: Path) -> bool:
    """Return True if graph.json was changed."""
    shared = json.loads((vault / ".obsidian" / "graph-colors.json").read_text(encoding="utf-8"))
    path = vault / ".obsidian" / "graph.json"
    graph = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    if graph.get("colorGroups") == shared["colorGroups"]:
        return False
    graph["colorGroups"] = shared["colorGroups"]
    path.write_text(json.dumps(graph, indent=2) + "\n", encoding="utf-8")
    return True


if __name__ == "__main__":
    vault = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[2]
    print("graph colors restored" if apply_colors(vault) else "graph colors already set")
