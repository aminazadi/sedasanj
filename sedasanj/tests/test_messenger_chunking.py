"""Chunking tests: a markdown report has to arrive as messages a person can read.

These assert *invariants* rather than exact strings, because the exact split point is an
implementation detail while "no part overflows and no word breaks" is the contract:

1. every part fits the platform cap;
2. every word in the source still appears whole, in order;
3. a URL is never cut in half;
4. Persian never ends a part on a ZWNJ (U+200C) — that would fuse the last word of one message with
   the first of the next;
5. the pagination marker appears only when the message actually splits.
"""

from __future__ import annotations

import pytest

from app.services.messenger.chunking import (
    ZWNJ,
    UnbreakableText,
    first_paragraphs,
    preview_text,
    split_text,
    text_length,
    to_parts,
    to_plain_text,
)

# A report body that looks like the real thing: Persian prose with ZWNJ, a table, a link, numbers.
REPORT = """# گزارش عملکرد هفتگی

این گزارش برای مدیران سازمان تهیه شده است و خلاصهٔ تماس‌ها، کیفیت پاسخ‌گویی و عملکرد
اپراتورها را در بازهٔ هفتهٔ گذشته نشان می‌دهد. تمام اعداد از سامانهٔ صداسنج استخراج شده‌اند.

## خلاصهٔ تماس‌ها

| شاخص | مقدار | تغییر |
| --- | --- | --- |
| کل تماس‌ها | ۱۲٬۴۵۰ | +۸٪ |
| تماس‌های پاسخ داده‌شده | ۱۱٬۹۸۰ | +۹٪ |
| میانگین زمان مکالمه | ۲ دقیقه و ۱۲ ثانیه | −۵٪ |

## کیفیت پاسخ‌گویی

امتیاز کلی کیفیت در این هفته ۴٫۲ از ۵ بوده است. بیشترین دلیل افت امتیاز، تأخیر در پاسخ‌گویی
در بازهٔ ساعت ۱۴ تا ۱۶ است که هم‌زمان با اوج حجم تماس‌ها است. پیشنهاد می‌شود در این بازه یک
اپراتور اضافه در شیفت قرار بگیرد. بررسی دقیق‌تر نشان می‌دهد که تعداد تماس‌های رهاشده در همین
بازه دو برابر سایر ساعات است، بنابراین تغییر شیفت باید پیش از هفتهٔ آینده اعمال شود.

## عملکرد اپراتورها

نفر اول با میانگین امتیاز ۴٫۸ و بدون هیچ تماس رهاشده بهترین عملکرد را داشته است. نفر دوم
با امتیاز ۴٫۵ در رتبهٔ بعدی قرار دارد. سه اپراتور دیگر امتیازی زیر ۴ گرفته‌اند و نیاز به
بازآموزی دارند. گروه بازآموزی می‌تواند از هفتهٔ آیندهٔ همین ماه آغاز شود و نتایج آن در گزارش
بعدی منعکس خواهد شد.

## پیوست

فهرست کامل تماس‌ها در پنل قابل مشاهده است:
https://panel.sedasanj.ir/reports/runs/9f2c1a4e-77b3-4a11-9c2e-1d3f5a6b7c8d
"""


def _words(text: str) -> list[str]:
    return [word for word in text.split() if word]


def _assert_words_survive(source: str, parts: list[str]) -> None:
    """Every whitespace-delimited token of the source is still intact, in order, across parts."""
    joined = "\n".join(parts)
    position = 0
    for word in _words(source):
        index = joined.find(word, position)
        assert index >= 0, f"word was cut or lost: {word!r}"
        position = index + len(word)


# --- Markdown to plain text -------------------------------------------------------------------


def test_headings_and_paragraphs_become_plain_text() -> None:
    plain = to_plain_text("# عنوان\n\nمتن گزارش است.")

    assert "#" not in plain
    assert "عنوان" in plain
    assert "متن گزارش است." in plain


def test_a_table_has_readable_columns_without_tab_stops() -> None:
    plain = to_plain_text("| شاخص | مقدار |\n| --- | --- |\n| تماس | ۱۲ |\n")

    assert plain == "شاخص  —  مقدار\nتماس  —  ۱۲"


def test_a_link_keeps_its_label_and_its_address() -> None:
    """Rubika does not auto-link, so a bare label would leave the destination unreachable."""
    plain = to_plain_text("گزارش در [پنل](https://panel.example/r/1) است.")

    assert "پنل" in plain
    assert "https://panel.example/r/1" in plain


def test_an_image_is_dropped_entirely() -> None:
    plain = to_plain_text("قبل ![نمودار](https://example/x.png) بعد")

    assert "نمودار" not in plain
    assert "x.png" not in plain
    assert "قبل" in plain and "بعد" in plain


def test_a_list_becomes_bulleted_lines() -> None:
    plain = to_plain_text("- یک\n- دو\n")

    assert "• یک" in plain
    assert "• دو" in plain


def test_ordered_lists_and_panel_links_keep_their_meaning() -> None:
    plain = to_plain_text(
        "3. **گزارش**\n4. [مشاهدهٔ تماس](/calls/123)",
        base_url="https://panel.example",
    )
    assert plain == "3. گزارش\n4. مشاهدهٔ تماس (https://panel.example/calls/123)"


def test_html_markup_and_corrupt_characters_are_removed_without_breaking_persian() -> None:
    plain = to_plain_text(
        "\ufeff<strong>می\u200cشود</strong><br>\r\n\ufffd👩\u200d💻 \x00\u202e۱۲۴۰ و `<span>`"
    )
    assert plain == "می\u200cشود\n\n👩\u200d💻 ۱۲۴۰ و <span>"


def test_html_entities_are_decoded() -> None:
    assert to_plain_text("a &amp; b &lt;c&gt;") == "a & b <c>"


def test_empty_input_is_empty() -> None:
    assert to_plain_text("") == ""
    assert to_plain_text("   \n\n  ") == ""


# --- Splitting --------------------------------------------------------------------------------


def test_short_text_is_one_part_without_a_marker() -> None:
    parts = split_text("یک متن کوتاه.", 100)

    assert parts == ["یک متن کوتاه."]


def test_empty_text_produces_no_parts() -> None:
    assert split_text("   ", 100) == []


def test_every_part_respects_the_cap() -> None:
    parts = split_text(REPORT, 400)

    assert len(parts) > 1
    assert all(len(part) <= 400 for part in parts)


def test_no_persian_word_is_cut() -> None:
    """The core guarantee: a report is prose, and half a word is not prose."""
    parts = split_text(REPORT, 300)

    _assert_words_survive(REPORT, parts)


def test_no_part_ends_on_a_zwnj() -> None:
    """A trailing ZWNJ joins the next message's first letter to a word that already ended."""
    text = ("می" + ZWNJ + "خواهم ") * 200
    parts = split_text(text, 120)

    assert len(parts) > 1
    assert not any(part.endswith(ZWNJ) for part in parts)


def test_a_url_is_never_split() -> None:
    url = "https://panel.sedasanj.ir/reports/runs/9f2c1a4e-77b3-4a11-9c2e-1d3f5a6b7c8d"
    text = ("فهرست کامل تماس ها در پنل قابل مشاهده است. " * 8) + url
    parts = split_text(text, 300)

    holders = [part for part in parts if url in part]
    assert len(holders) == 1
    # And it was not chopped: no part contains a fragment of it.
    assert not any("9f2c1a4e-77b3" in part for part in parts if url not in part)


def test_a_single_oversized_url_is_never_cut() -> None:
    url = "https://panel.example/" + "x" * 1000

    with pytest.raises(UnbreakableText):
        split_text(url, 100)
    assert preview_text(f"نتیجه\n\n{url}", 100).text == "نتیجه"


def test_emoji_clusters_fit_the_utf16_budget_and_remain_whole() -> None:
    emoji = "👩\u200d💻"
    parts = split_text(" ".join([emoji] * 30), 100)

    assert all(text_length(part) <= 100 for part in parts)
    assert [word for part in parts for word in part.split()] == [emoji] * 30


def test_a_tiny_cap_is_rejected() -> None:
    with pytest.raises(ValueError):
        split_text("text", 50)


def test_paragraphs_are_the_preferred_boundary() -> None:
    first = "الف " * 20
    second = "بب " * 20
    parts = split_text(f"{first}\n\n{second}", 100)

    assert parts == [first.strip(), second.strip()]


# --- to_parts, the entry point ----------------------------------------------------------------


def test_a_short_markdown_report_is_one_message_with_no_numbering() -> None:
    parts = to_parts("# عنوان\n\nمتن کوتاه.", 3800)

    assert len(parts) == 1
    assert "(1/1)" not in parts[0]


def test_a_long_report_is_numbered_and_every_part_fits() -> None:
    """The marker is added after splitting, so it must not push a part over the platform cap."""
    parts = to_parts(REPORT * 3, 500)

    assert len(parts) > 2
    assert all(len(part) <= 500 for part in parts)
    assert parts[0].endswith(f"(1/{len(parts)})")
    assert parts[-1].endswith(f"({len(parts)}/{len(parts)})")


def test_numbering_is_consistent_across_all_parts() -> None:
    parts = to_parts(REPORT * 2, 400)
    total = len(parts)

    for index, part in enumerate(parts, start=1):
        assert part.endswith(f"({index}/{total})")


def test_the_real_telegram_cap_holds_for_a_realistic_report() -> None:
    """Shipped caps: 4096 hard, 3800 conservatively. A 3× report must stay inside 3800."""
    parts = to_parts(REPORT * 3, 3800)

    assert all(len(part) <= 3800 for part in parts)
    _assert_words_survive(to_plain_text(REPORT * 3), [p.rsplit("\n(", 1)[0] for p in parts])


def test_markdown_passthrough_is_opt_in() -> None:
    """Nothing ships with `supports_markdown=True`, but the switch must not silently drop syntax."""
    parts = to_parts("# عنوان\n\n**متن**", 3800, supports_markdown=True)

    assert len(parts) == 1
    assert "**متن**" in parts[0]


def test_a_report_with_only_markup_produces_no_parts() -> None:
    """An image-only report flattens to nothing; the caller must send nothing, not an empty part."""
    assert to_parts("![x](https://example/y.png)", 3800) == []


# --- first_paragraphs, the markdown format ---------------------------------------------------


def test_a_short_report_is_not_truncated() -> None:
    result = first_paragraphs("# عنوان\n\nمتن.", 3800)

    assert result.truncated is False
    assert "متن." in result.text


def test_a_long_report_is_cut_on_a_paragraph_boundary() -> None:
    result = first_paragraphs(REPORT * 3, 600)

    assert result.truncated is True
    assert len(result.text) <= 600
    # A paragraph boundary, not a mid-sentence cut.
    assert not result.text.endswith(ZWNJ)
    assert result.text.split()[-1] in to_plain_text(REPORT * 3).split()


def test_first_paragraphs_never_exceeds_the_cap_even_with_one_huge_paragraph() -> None:
    single = "یک جملهٔ بسیار بلند. " * 300
    result = first_paragraphs(single, 400)

    assert result.truncated is True
    assert len(result.text) <= 400
