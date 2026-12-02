"""Execute one read-only library query and print one JSON object per row."""
import argparse
import json
from pathlib import Path
import sqlite3

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("database", type=Path)
parser.add_argument("query", type=Path)
parser.add_argument("--case", choices=("fang", "kobold", "mage"))
parser.add_argument("--fight", help="select a fight by its exact ID")
args = parser.parse_args()
with sqlite3.connect(args.database.resolve().as_uri() + "?mode=ro", uri=True) as db:
    db.row_factory = sqlite3.Row
    for row in db.execute(args.query.read_text(encoding="utf-8"), {"case": args.case, "fight": args.fight}):
        print(json.dumps(dict(row), ensure_ascii=False))
