"""Canonical, non-executable, versioned integrity records. No trust in archive names."""

import hashlib
import io
import json
import zipfile
import zlib
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


def canonical(obj: object) -> bytes:
    return json.dumps(
        obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")


def checksum(obj: object) -> str:
    return hashlib.sha256(canonical(obj)).hexdigest()


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)


class Entry(Strict):
    id: str = Field(max_length=36)
    digest: str = Field(pattern=r"^[a-f0-9]{64}$")
    size: int = Field(gt=0, le=65536)


class Manifest(Strict):
    version: Literal["manifest-1"]
    collection: str
    incident: str | None
    experiment: str | None
    created: str
    mode: str
    gaps: list[str]
    entries: list[Entry] = Field(min_length=1, max_length=500)


class Body(Strict):
    version: Literal["evidence-1"] = "evidence-1"
    id: str
    collection: str
    incident: str | None
    collected: str
    occurred: str
    kind: str
    source: str
    record: str
    data: dict[str, Any]
    method: Literal["local projection"] = "local projection"


def verify(
    manifest: dict[str, Any], root: str, items: dict[str, dict[str, Any]], one: str | None = None
) -> str:
    try:
        m = Manifest.model_validate(manifest)
        entries = {e.id: e for e in m.entries}
        if len(entries) != len(m.entries):
            return "INVALID_FORMAT"
        if checksum(manifest) != root:
            return "MODIFIED"
        if one and one not in entries:
            return "MISSING"
        if not one and set(items) - set(entries):
            return "MODIFIED"
        for k in [one] if one else entries:
            if k not in items:
                return "MISSING"
            body = Body.model_validate(items[k])
            if datetime.fromisoformat(body.occurred).utcoffset() is None:
                return "INVALID_FORMAT"
            if (
                body.collection != m.collection
                or body.id != k
                or body.incident != m.incident
                or body.collected != m.created
                or entries[k].digest != checksum(items[k])
                or entries[k].size != len(canonical(items[k]))
            ):
                return "MODIFIED"
        return "INCOMPLETE" if not one and m.gaps else "VERIFIED"
    except (ValueError, KeyError, TypeError, RecursionError, OverflowError):
        return "INVALID_FORMAT"


NAMES = {
    "manifest.json",
    "items.json",
    "timeline.csv",
    "custody.json",
    "instructions.txt",
    "index.json",
}


def verify_zip(blob: bytes) -> str:
    if len(blob) > 8000000:
        return "INVALID_FORMAT"
    try:
        with zipfile.ZipFile(io.BytesIO(blob)) as z:
            names = z.namelist()
            if len(names) != len(set(names)) or set(names) - NAMES:
                return "INVALID_FORMAT"
            if set(names) != NAMES:
                return "MISSING"
            if sum(i.file_size for i in z.infolist()) > 10000000:
                return "INVALID_FORMAT"
            index = json.loads(z.read("index.json"))
            if not isinstance(index, dict) or set(index) != NAMES - {"index.json"}:
                return "INVALID_FORMAT"
            manifest = json.loads(z.read("manifest.json"))
            if set(manifest) != {"manifest", "checksum"}:
                return "INVALID_FORMAT"
            items = json.loads(z.read("items.json"))
            if not isinstance(items, dict):
                return "INVALID_FORMAT"
            result = verify(manifest["manifest"], manifest["checksum"], items)
            if result not in ("VERIFIED", "INCOMPLETE"):
                return result
            if any(hashlib.sha256(z.read(k)).hexdigest() != v for k, v in index.items()):
                return "MODIFIED"
            return result
    except (
        ValueError,
        KeyError,
        TypeError,
        zipfile.BadZipFile,
        zlib.error,
        RuntimeError,
        RecursionError,
        OverflowError,
    ):
        return "INVALID_FORMAT"
