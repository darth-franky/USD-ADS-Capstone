"""Read committed analysis artifacts and locate the capstone repository."""

import json
from pathlib import Path


def find_root(start=None):
    """Find the repository root from the root or a nested notebook folder."""
    start = Path.cwd() if start is None else Path(start).resolve()
    for candidate in (start, *start.parents):
        if (candidate / "data/results/modeling/model_scores.csv").is_file():
            return candidate
    raise FileNotFoundError("Open Jupyter from the complete capstone repository.")


def read_json(path):
    """Read a committed UTF-8 JSON artifact."""
    return json.loads(Path(path).read_text(encoding="utf-8"))


def figure_path(root, relative_path):
    """Prefer the organized image folder, falling back to original outputs."""
    relative_path = Path(relative_path)
    organized = root / "images" / relative_path.name
    if organized.is_file():
        return organized
    original = root / relative_path
    if original.is_file():
        return original
    raise FileNotFoundError(original)
