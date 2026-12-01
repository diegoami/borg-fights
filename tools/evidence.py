"""Read the pinned evidence manifest and verify downloads before use."""
from contextlib import contextmanager
import gzip
import hashlib
import json
import lzma
from pathlib import Path
import tempfile
from urllib.request import urlopen


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def open_text(path):
    if path.suffix == ".gz":
        return gzip.open(path, "rt", encoding="utf-8")
    if path.suffix == ".xz":
        return lzma.open(path, "rt", encoding="utf-8")
    return path.open(encoding="utf-8")


@contextmanager
def evidence_record(location):
    """Translate malformed record shapes into a source-specific import error."""
    try:
        yield
    except (KeyError, IndexError, TypeError) as error:
        raise ValueError(f"{location}: malformed evidence record ({error})") from error


class Evidence:
    def __init__(self, manifest, cache, connection):
        data = json.loads(manifest.read_text())
        self.items = {item["id"]: item for item in data["artifacts"]}
        if data["schema"] != "borg-fights/source-manifest@1" or len(self.items) != len(data["artifacts"]):
            raise ValueError(f"{manifest}: unknown schema or duplicate artifact ID")
        for item in self.items.values():
            if Path(item["file"]).name != item["file"] or not item["url"].startswith("https://"):
                raise ValueError(f"{manifest}: invalid artifact filename or URL")
        self.cache = cache
        self.connection = connection
        cache.mkdir(parents=True, exist_ok=True)

    def get(self, artifact_id):
        item = self.items[artifact_id]
        path = self.cache / item["file"]
        if not path.exists():
            with tempfile.NamedTemporaryFile(dir=self.cache, delete=False) as temporary:
                candidate = Path(temporary.name)
            try:
                print(f"Downloading {item['file']}", flush=True)
                with urlopen(item["url"], timeout=90) as response, candidate.open("wb") as target:
                    while chunk := response.read(1024 * 1024):
                        target.write(chunk)
                self.verify(candidate, item)
                candidate.replace(path)
            finally:
                candidate.unlink(missing_ok=True)
        self.verify(path, item)
        self.connection.execute(
            "INSERT OR IGNORE INTO artifact VALUES (?, ?, ?, ?, ?, ?, ?)",
            (artifact_id, item["url"], item["original_url"], item["revision"],
             item["sha256"], item["bytes"], item["completeness"]),
        )
        return path

    @staticmethod
    def verify(path, expected):
        if path.stat().st_size != expected["bytes"] or digest(path) != expected["sha256"]:
            raise ValueError(f"{path}: evidence size or SHA-256 differs from the manifest or receipt")

    def source(self, artifact_id, member="", path=None, expected=None):
        if path is None:
            path = self.get(artifact_id)
        if expected is not None:
            self.verify(path, expected)
        source_id = f"{artifact_id}:{member}" if member else artifact_id
        metadata = (artifact_id, member, expected["sha256"] if expected else digest(path), path.stat().st_size)
        registered = self.connection.execute(
            "SELECT artifact_id, member, sha256, bytes FROM source WHERE source_id = ?", (source_id,)
        ).fetchone()
        if registered is None:
            self.connection.execute("INSERT INTO source VALUES (?, ?, ?, ?, ?)", (source_id, *metadata))
        elif tuple(registered) != metadata:
            raise ValueError(f"{source_id}: conflicting source registration")
        return source_id, path
