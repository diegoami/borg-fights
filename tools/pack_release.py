"""Package a validated pilot database and checksum the versioned release assets."""
import argparse
import gzip
import json
from pathlib import Path
import shutil
import sqlite3

from evidence import Evidence, digest

ROOT = Path(__file__).resolve().parents[1]


def pack(database, cache, output):
    with sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True) as db:
        if (db.execute("PRAGMA integrity_check").fetchone() != ("ok",)
                or db.execute("PRAGMA foreign_key_check").fetchone()
                or db.execute("SELECT count(DISTINCT reference_case) FROM fight").fetchone() != (3,)):
            raise ValueError("expected a validated three-case pilot database")
    manifest = ROOT / "evidence/manifest.json"
    archived = [item for item in json.loads(manifest.read_text())["artifacts"]
                if item["url"].startswith("https://github.com/diegoami/borg-fights/releases/download/")]
    for item in archived:
        Evidence.verify(cache / item["file"], item)

    output.mkdir(parents=True, exist_ok=True)
    packaged = output / "fights.sqlite.gz"
    with database.open("rb") as source, packaged.open("wb") as target:
        with gzip.GzipFile(filename="", mode="wb", fileobj=target, mtime=0) as compressed:
            shutil.copyfileobj(source, compressed)
    retained_manifest = output / "source-manifest.json"
    shutil.copyfile(manifest, retained_manifest)
    assets = [packaged, retained_manifest]
    for item in archived:
        path = output / item["file"]
        shutil.copyfile(cache / item["file"], path)
        assets.append(path)
    (output / "SHA256SUMS").write_text("".join(
        f"{digest(path)}  {path.name}\n" for path in sorted(assets)
    ))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    parser.add_argument("cache", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    pack(args.database, args.cache, args.output)
