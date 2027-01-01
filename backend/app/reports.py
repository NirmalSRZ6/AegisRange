import csv
import io
from collections.abc import Iterable
from importlib import import_module
from textwrap import wrap
from typing import Any

from fastapi import Response

from app.ml import safe


def download(body: bytes | str, filename: str, mime: str) -> Response:
    return Response(
        body,
        media_type=mime,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "X-Content-Type-Options": "nosniff",
        },
    )


def table(rows: Iterable[Iterable[Any]]) -> bytes:
    buf = io.StringIO()
    writer = csv.writer(buf)
    for row in rows:
        writer.writerow([safe(cell) for cell in row])
    return buf.getvalue().encode("utf-8-sig")


def pdf(title: str, key: str, sections: list[tuple[str, list[str]]]) -> bytes:
    """Write a deterministic text-only report using PDF's built-in fonts."""
    pydyf = import_module("pydyf")
    doc = pydyf.PDF()
    doc.info["Title"] = pydyf.String("AegisRange | " + title)
    doc.info["Author"] = pydyf.String("AegisRange")
    fonts = pydyf.Dictionary()
    for name in ("Helvetica", "Helvetica-Bold", "Courier"):
        font = pydyf.Dictionary({"Type": "/Font", "Subtype": "/Type1", "BaseFont": "/" + name})
        doc.add_object(font)
        fonts[name] = font.reference
    resources = pydyf.Dictionary({"Font": fonts})
    doc.add_object(resources)

    def text(page: Any, x: int, y: int, font: str, size: float, value: str) -> None:
        # Keep report values out of PDF operators. The writer escapes literal strings.
        page.begin_text()
        page.set_font_size(font, size)
        page.move_text_to(x, y)
        page.show_text_string("".join(c if " " <= c <= "~" else "?" for c in value))
        page.end_text()

    def start_page() -> tuple[Any, int]:
        page = pydyf.Stream(compress=True)
        doc.add_object(page)
        doc.add_page(
            pydyf.Dictionary(
                {
                    "Type": "/Page",
                    "Parent": doc.pages.reference,
                    "MediaBox": pydyf.Array([0, 0, 595, 842]),
                    "Resources": resources.reference,
                    "Contents": page.reference,
                }
            )
        )
        page.set_color_rgb(0.055, 0.13, 0.24)
        page.rectangle(0, 734, 595, 108)
        page.fill()
        page.set_color_rgb(0.47, 0.84, 0.94)
        text(page, 42, 808, "Helvetica-Bold", 10, "AEGISRANGE    /    SYNTHETIC RESEARCH")
        page.set_color_rgb(1, 1, 1)
        text(page, 42, 776, "Helvetica-Bold", 19, title)
        text(page, 42, 751, "Helvetica", 9, key)
        page.set_color_rgb(0.28, 0.38, 0.49)
        text(page, 42, 30, "Helvetica", 9, "LOCAL LABORATORY     /     Exploratory evidence only")
        text(page, 505, 30, "Helvetica", 9, f"Page {doc.pages['Count']}")
        return page, 704

    page, y = start_page()
    for heading, lines in sections:
        if y < 115:
            page, y = start_page()
        page.set_color_rgb(0.05, 0.32, 0.58)
        text(page, 42, y, "Helvetica-Bold", 13, heading[:70])
        y -= 21
        for line in lines:
            for s in wrap(line.encode("ascii", "replace").decode(), 88, break_on_hyphens=False):
                if y < 62:
                    page, y = start_page()
                page.set_color_rgb(0.10, 0.18, 0.29)
                text(page, 42, y, "Courier", 9.4, s)
                y -= 13
            y -= 3
        y -= 10
    buf = io.BytesIO()
    doc.write(buf)
    return buf.getvalue()
