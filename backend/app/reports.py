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
    buf = io.BytesIO()
    page = import_module("reportlab.pdfgen.canvas").Canvas(
        buf, pagesize=(595, 842), pageCompression=1, invariant=True
    )
    page.setTitle("AegisRange | " + title)
    page.setAuthor("AegisRange")

    def head() -> int:
        page.setFillColorRGB(0.055, 0.13, 0.24)
        page.rect(0, 734, 595, 108, fill=1, stroke=0)
        page.setFillColorRGB(0.47, 0.84, 0.94)
        page.setFont("Helvetica-Bold", 10)
        page.drawString(42, 808, "AEGISRANGE    /    SYNTHETIC RESEARCH")
        page.setFillColorRGB(1, 1, 1)
        page.setFont("Helvetica-Bold", 19)
        page.drawString(42, 776, title)
        page.setFont("Helvetica", 9)
        page.drawString(42, 751, key)
        page.setFillColorRGB(0.28, 0.38, 0.49)
        page.drawString(42, 30, "LOCAL LABORATORY     /     Exploratory evidence only")
        page.drawRightString(555, 30, "Page " + str(page.getPageNumber()))
        return 704

    y = head()
    for heading, lines in sections:
        if y < 115:
            page.showPage()
            y = head()
        page.setFont("Helvetica-Bold", 13)
        page.setFillColorRGB(0.05, 0.32, 0.58)
        page.drawString(42, y, heading[:70])
        y -= 21
        for line in lines:
            for s in wrap(line.encode("ascii", "replace").decode(), 88, break_on_hyphens=False):
                if y < 62:
                    page.showPage()
                    y = head()
                page.setFillColorRGB(0.10, 0.18, 0.29)
                page.setFont("Courier", 9.4)
                page.drawString(42, y, s)
                y -= 13
            y -= 3
        y -= 10
    page.save()
    return buf.getvalue()
