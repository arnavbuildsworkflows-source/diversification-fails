import hashlib
import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path

import jsonschema

MAX_BYTES = 5_000_000
PUBLIC_FOLDERS = {"web", "docs", "public", "static"}


def require_private(path: Path) -> None:
    """Refuse a private output inside a folder that is committed or served."""
    parts = {part.lower() for part in Path(path).resolve().parts}
    if parts & PUBLIC_FOLDERS:
        raise ValueError(f"private output may not be written to a public folder: {path}")


def publish_cleared(source: Path, target: Path, clearance: Path) -> Path:
    """Copy into a public folder only a file whose SHA-256 the owner has listed."""
    data = Path(source).read_bytes()
    lines = Path(clearance).read_text().splitlines() if Path(clearance).is_file() else []
    # only the first word of an uncommented line counts, so "# <hash>" revokes it
    listed = [line.split()[0] for line in lines if line.strip() and not line.lstrip().startswith("#")]
    if hashlib.sha256(data).hexdigest() not in listed:
        raise ValueError(f"not cleared for publication: {source} (see {clearance})")
    Path(target).parent.mkdir(parents=True, exist_ok=True)
    Path(target).write_bytes(data)
    return Path(target)


@dataclass(frozen=True)
class Meta:
    schema: str
    repo: str
    version: str
    commit: str
    generated: str
    source: str
    note: str

    def __post_init__(self) -> None:
        if not all(asdict(self).values()):
            raise ValueError("every meta field is required")
        if not re.fullmatch(r"[0-9a-f]{7,40}", self.commit):
            raise ValueError("commit must be a git hash")
        if self.version == "demo" and "sample" not in self.note.lower():
            raise ValueError("demo output must be labelled as sample data")


def write_results(meta: Meta, payload: dict, schema_path: Path, out_path: Path) -> Path:
    """Validate then replace atomically; an existing file survives any failure."""
    if meta.version != "demo":
        require_private(out_path)
    document = {"meta": asdict(meta), **payload}
    text = json.dumps(document, allow_nan=False, separators=(",", ":"))
    try:
        jsonschema.validate(document, json.loads(Path(schema_path).read_text()))
    except jsonschema.ValidationError as error:
        raise ValueError(f"schema check failed: {error.message}") from error
    data = text.encode()
    if len(data) >= MAX_BYTES:
        raise ValueError(f"result is {len(data)} bytes; limit is under {MAX_BYTES}")
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    temporary = out_path.with_suffix(".tmp")
    temporary.write_bytes(data)
    temporary.replace(out_path)
    return out_path
