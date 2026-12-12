"""Generate a dependency-free, offline sensitivity explorer."""

import csv
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]


def rows(name):
    with (root / "data" / (name + ".csv")).open() as f:
        return [list(map(int, r)) for r in list(csv.reader(f))[1:]]


payload = [rows("batches"), rows("limits"), rows("overhead")[0]]
html = (root / "scripts" / "calculator.template.html").read_text(encoding="utf8")
(root / "results" / "calculator.html").write_text(
    html.replace("/*DATA*/", json.dumps(payload, separators=(",", ":"))),
    encoding="utf8",
)
