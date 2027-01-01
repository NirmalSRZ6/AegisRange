"""Check the rendered page content independently of the PDF writer."""

import re
import zlib
from pathlib import Path

from app.reports import pdf


def pages(document: bytes) -> list[bytes]:
    assert document.startswith(b"%PDF-") and document.rstrip().endswith(b"%%EOF")
    xref = int(document.split(b"startxref\n")[-1].splitlines()[0])
    assert document[xref:].startswith(b"xref\n")
    streams = re.findall(rb"\nstream\n(.*?)\nendstream", document, re.DOTALL)
    assert streams and len(re.findall(rb"/Type\s*/Page\b", document)) == len(streams)
    return [zlib.decompress(stream) for stream in streams]


def test_report_escapes_text_and_handles_long_values() -> None:
    sections = [("Scope (test)", [r"one (two) \ three", "café\x00", "X" * 90])]
    data = pdf("Example", "CASE-1", sections)
    assert data == pdf("Example", "CASE-1", sections)
    (page,) = pages(data)
    assert rb"(Scope \(test\)) Tj" in page
    assert rb"(one \(two\) \\ three) Tj" in page
    assert b"(caf??) Tj" in page
    assert b"(" + b"X" * 88 + b") Tj" in page and b"(XX) Tj" in page


def test_report_multipage_content_and_headers() -> None:
    rows = [f"Observation {i:03}" for i in range(120)]
    data = pdf("Defensive benchmark", "CASE-2", [("Timeline", rows), ("End", ["Final row"])])
    contents = pages(data)
    assert len(contents) >= 3
    for number, page in enumerate(contents, 1):
        assert b"(Defensive benchmark) Tj" in page and b"(CASE-2) Tj" in page
        assert f"(Page {number}) Tj".encode() in page
    assert re.findall(rb"\((Observation \d+)\) Tj", b"".join(contents)) == [
        row.encode() for row in rows
    ]
    assert b"(Final row) Tj" in contents[-1]


def test_reviewed_python_dependencies() -> None:
    root = Path(__file__).resolve().parents[1]

    def pins(file: str) -> set[str]:
        return {
            line.split()[0].lower()
            for line in (root / file).read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.startswith("#")
        }

    dev = pins("requirements-dev.txt")
    runtime = pins("requirements.txt")
    assert dev == pins("requirements-win312.lock")
    assert runtime <= dev
    assert not {"pillow", "reportlab"} & {item.split("==")[0] for item in dev}
    assert any(item.startswith("pydyf==") for item in runtime)
