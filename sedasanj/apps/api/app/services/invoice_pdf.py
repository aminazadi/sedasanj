"""The buyer's invoice as a private Persian PDF, built from the stored invoice lines."""

from __future__ import annotations

from datetime import UTC, datetime

from fastapi.responses import Response

from app.models import Invoice, Order
from app.services import document_pdf
from app.services.call_export import to_jalali
from app.services.jalase_accounts import mask_mobile

STATUS_LABELS = {
    "paid": "پرداخت‌شده",
    "partially_refunded": "بازپرداخت جزئی",
    "refunded": "بازپرداخت‌شده",
}


def _toman(value: int | float) -> str:
    return document_pdf.number(value) + " تومان"


def build(invoice: Invoice, order: Order) -> document_pdf.Document:
    """A4 invoice with the same lines, tax and totals the buyer saw at checkout."""
    issued = invoice.issued_at if invoice.issued_at is not None else datetime.now(UTC)
    rows: list[list[str]] = []
    for line in invoice.lines or []:
        if not isinstance(line, dict):
            continue
        rows.append(
            [
                str(line.get("description") or line.get("kind") or ""),
                document_pdf.number(int(line.get("quantity") or 0)),
                _toman(int(line.get("unit_price_toman") or 0)),
                _toman(int(line.get("total_toman") or 0)),
            ]
        )
    table = ["شرح", "تعداد", "مبلغ واحد", "جمع"]
    lines = [
        f"| {' | '.join(table)} |",
        f"| {' | '.join('---' for _ in table)} |",
        *[f"| {' | '.join(row)} |" for row in rows],
    ]
    summary = [
        "",
        f"**جمع خالص:** {_toman(invoice.net_toman)}",
        f"**مالیات بر ارزش افزوده ({document_pdf.number(invoice.tax_percent)}٪):** "
        f"{_toman(invoice.tax_toman)}",
        f"**مبلغ نهایی:** {_toman(invoice.amount_toman)}",
        "",
        "این فاکتور به صورت الکترونیکی صادر شده است و برای پیگیری سفارش قابل استفاده است.",
    ]
    return document_pdf.Document(
        title=f"فاکتور خرید {invoice.number}",
        kind="جلسه‌نگار",
        metadata=[
            ("شمارهٔ فاکتور", invoice.number),
            ("شمارهٔ سفارش", order.number),
            ("تاریخ صدور", to_jalali(issued).translate(document_pdf.DIGITS)),
            ("خریدار", order.customer_name or "کاربر جلسه‌نگار"),
            ("موبایل", mask_mobile(order.customer_mobile or "")),
            ("وضعیت", STATUS_LABELS.get(order.status, order.status)),
        ],
        markdown="\n".join([*lines, *summary]),
    )


async def download(invoice: Invoice, order: Order) -> Response:
    return await document_pdf.download(build(invoice, order), "jalase-invoice", invoice.id)
