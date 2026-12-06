"""Turn a finished scheduled report into the bytes a messenger can carry.

Three formats, three different jobs:

- `pdf` — the same A4 document the panel's download button produces (`document_pdf`), built from
  the same `Document(...)` so a report read in a chat is the report read in the panel. `render` is
  CPU-bound and takes a global lock, so the caller runs it in a threadpool and caches the bytes;
  twenty recipients must not mean twenty renders.
- `xlsx` — a new renderer here, not `assistant_export_renderers`: that one renders row/column
  datasets, and a report is markdown prose. This one puts the report's text into a single RTL sheet
  with a header block, so an accountant can open it in Excel rather than parse a chat message.
- `markdown` — deliberately *not* a file. A `.md` attachment is useless on a phone; this flattens
  the report to plain text for `sendMessage` and reserves room for the full report link.

Every entry point here is pure: bytes in, bytes out, no database, no network, no clock.
"""

from __future__ import annotations

import io
import re
from typing import Any
from uuid import UUID

from markdown_it import MarkdownIt
from markdown_it.tree import SyntaxTreeNode

from app.services import document_pdf
from app.services.export_cells import safe_cell
from app.services.messenger.chunking import to_plain_text, with_footer

MEDIA_TYPES = {
    "pdf": "application/pdf",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "markdown": "text/plain",
}

# Filenames are shown to the recipient, and every platform rejects `/`, so the report title is
# reduced to its safe characters rather than escaped.
_UNSAFE = re.compile(r"[\\/:*?\"<>|\x00-\x1f]+")
MARKDOWN = MarkdownIt("commonmark", {"html": False}).enable("table")


def filename(title: str, run_id: UUID, fmt: str) -> str:
    stem = _UNSAFE.sub(" ", title).strip(" .") or "report"
    suffix = {"pdf": ".pdf", "xlsx": ".xlsx"}.get(fmt, ".txt")
    return f"{stem[:60]}-{str(run_id)[:8]}{suffix}"


def document_for(
    *,
    title: str,
    run_name: str,
    window: str,
    zone_key: str,
    content: str,
    charts: list[dict[str, Any]] | None = None,
) -> document_pdf.Document:
    """The one `Document` both the panel download and the messenger delivery build.

    Kept here rather than in either caller: the panel already renders this exact document, and a
    delivery that dropped the window line or the charts would be a *different* report with the
    same title.
    """
    metadata = [("بازه گزارش", window.translate(document_pdf.DIGITS))]
    if title and title != run_name:
        metadata.append(("نام زمان‌بندی", run_name))
    metadata.append(("منطقه زمانی", zone_key))
    return document_pdf.Document(
        title=title or run_name,
        kind="گزارش زمان‌بندی‌شده",
        metadata=metadata,
        markdown=content,
        charts=list(charts or []),
    )


def pdf(document: document_pdf.Document) -> bytes:
    """Render synchronously; the worker wraps this in `run_in_threadpool`."""
    return document_pdf.render(document)


def xlsx(*, title: str, window: str, content: str) -> bytes:
    """The report as one RTL worksheet: a header block, then the report's lines and tables."""
    from openpyxl import Workbook
    from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
    from openpyxl.styles import Alignment, Font

    book = Workbook()
    sheet = book.active
    assert sheet is not None  # a fresh workbook always has one
    sheet.title = "گزارش"
    sheet.sheet_view.rightToLeft = True
    sheet.append([safe_cell(title)])
    sheet.append([safe_cell(f"بازه گزارش: {window}")])
    sheet.append([])
    for row in _table_rows(content):
        values = [ILLEGAL_CHARACTERS_RE.sub("", cell)[:32767] for cell in row]
        sheet.append([safe_cell(value) for value in values])
    for index, cells in enumerate(sheet, start=1):
        for cell in cells:
            cell.alignment = Alignment(horizontal="right", vertical="top", wrap_text=True)
            cell.font = Font(name="YekanBakh", size=11, bold=index <= 2)
            cell.data_type = "s"
    sheet.column_dimensions["A"].width = 100
    output = io.BytesIO()
    book.save(output)
    return output.getvalue()


def _table_rows(content: str) -> list[tuple[str, ...]]:
    """One row per markdown block. Tables become their rows; paragraphs become one wide cell."""
    rows: list[tuple[str, ...]] = []
    for node in SyntaxTreeNode(MARKDOWN.parse(content)).children:
        if node.type == "table":
            for section in node.children:
                for line in section.children:
                    rows.append(tuple(_plain(cell) for cell in line.children))
            rows.append(())
            continue
        if node.type in {"heading", "paragraph", "fence", "code_block", "blockquote", "list"}:
            text = _flatten(node)
            if text:
                rows.append((text,))
    return rows


def _flatten(node: SyntaxTreeNode) -> str:
    parts: list[str] = []
    for child in node.walk():
        if child.type in {"text", "code_inline", "fence", "code_block"}:
            parts.append(child.content)
        elif child.type in {"softbreak", "hardbreak"}:
            parts.append("\n")
    return "".join(parts).strip()


def _plain(node: SyntaxTreeNode) -> str:
    return "".join(
        child.content
        for child in node.walk()
        if child.type in {"text", "code_inline", "fence", "code_block"}
    ).strip()


def outbound_file(*, title: str, run_id: UUID, fmt: str, content: bytes) -> Any:
    """The `OutboundFile` an adapter takes. Imported lazily so this module stays bytes-only."""
    from app.services.messenger.base import OutboundFile

    return OutboundFile(
        filename=filename(title, run_id, fmt),
        content=content,
        mime_type=MEDIA_TYPES[fmt],
    )


def view_link(url: str) -> str:
    return f"مشاهدهٔ گزارش کامل و نمودارها:\n{url}"


def text(
    *,
    title: str,
    window: str,
    content: str,
    report_url: str,
    max_chars: int = 3800,
    base_url: str = "",
) -> str:
    """The chat-sized form: a plain-text rendering with the shared report link at the end.

    No `*.md` attachment. A phone cannot open one usefully, and Rubika does not auto-link a URL in
    a caption, so the link has to be in the body text where it can be tapped.
    """
    body = to_plain_text(document_pdf.without_title(content, title), base_url=base_url)
    return with_footer(f"{title}\n{window}\n\n{body}", view_link(report_url), max_chars)


def failure_digest(
    *,
    title: str,
    window: str,
    error_code: str | None,
    error_detail: str | None,
    panel_url: str,
    missing: list[str],
) -> str:
    """One report's fate, in the chat-sized form. A failure is one message, not one per recipient.

    Two things it must never do: repeat itself per chat (five recipients, five identical lines),
    and leave a recipient guessing what to do. So it names the window, the code an operator will
    search for, the sentence already written for that code, one action, and the panel link — and
    when the report itself succeeded but some channels were gone, it says that instead of claiming
    a failure that did not happen.
    """
    lines = [title, window, ""]
    if error_code is not None:
        lines.append(f"گزارش ساخته نشد: {error_detail or 'ساخت گزارش ناموفق بود.'}")
        lines.append(f"کد خطا: {error_code}")
        action = "در پنل، گزارش را دوباره اجرا کنید یا تنظیمات هوش مصنوعی را بررسی کنید."
    else:
        lines.append("گزارش ساخته شد، اما به بخشی از مقصدها نرسید.")
        action = "در پنل، فهرست گفتگوهای متصل را بررسی کنید و مقصدهای ازکارافتاده را حذف کنید."
    if missing:
        names = "، ".join(missing[:5])
        more = f" و {len(missing) - 5} مقصد دیگر" if len(missing) > 5 else ""
        lines.append(f"مقصد ناموجود: {names}{more}")
    lines += ["", action, "", f"گزارش در پنل: {panel_url}"]
    return "\n".join(lines)
