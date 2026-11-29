"""Turn a markdown report into messenger messages that do not break words or links.

A scheduled report is markdown with tables and Persian prose. A messenger gets plain text and a
hard character cap, so something has to give — but it must give in the right place:

1. **Never inside a word.** Persian words carry ZWNJ (U+200C) and are otherwise unbroken; cutting
   between two letters produces two nonsense words.
2. **Never inside a URL.** A link split across two messages is two dead links.
3. **As late as possible.** Blank line, then line, then sentence end, then a hard cut.

`parse_mode` is deliberately not used in v1. MarkdownV2 requires escaping roughly a dozen
characters, and a Persian report full of numbers, dots and parentheses breaks it in ways that only
appear at the recipient. Plain text always arrives.

The pagination marker is added only when a message actually splits, so a short report reads as one
clean message instead of "1 of 1".
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from markdown_it import MarkdownIt

ZWNJ = "‌"
# Sentence terminators in both scripts. The Persian question mark is U+061F.
_SENTENCE_END = re.compile(r"(?<=[.!?؟٪])\s+")
# A token that must never be split: a URL, or a run of non-space characters.
_URL = re.compile(r"https?://\S+", re.IGNORECASE)


def _renderer() -> MarkdownIt:
    return MarkdownIt("commonmark", {"html": False, "linkify": False}).enable("table")


def to_plain_text(markdown: str) -> str:
    """Flatten markdown to text a messenger can show, keeping the words and losing the markup.

    `[label](url)` becomes `label (url)` because Rubika does not auto-link, so a bare label would
    make the destination unreachable. Images are dropped: their alt text is rarely meaningful in a
    report and a broken image marker is worse than nothing.
    """
    if not markdown.strip():
        return ""
    text = _renderer().render(markdown)
    # Links first, while the anchor is still intact.
    text = re.sub(
        r'<a href="([^"]*)"[^>]*>(.*?)</a>',
        lambda match: _flatten_link(match.group(2), match.group(1)),
        text,
        flags=re.DOTALL,
    )
    text = re.sub(r"<img\b[^>]*>", "", text, flags=re.IGNORECASE)
    # Table cells become tab-separated so a row still reads as a row.
    text = re.sub(r"</t[dh]>\s*<t[dh][^>]*>", "\t", text)
    text = re.sub(r"</tr>", "\n", text)
    text = re.sub(r"<li[^>]*>", "\n• ", text)
    text = re.sub(r"</(p|div|h[1-6]|table|thead|tbody|ul|ol|blockquote|pre)>", "\n\n", text)
    text = re.sub(r"<br\s*/?>", "\n", text)
    text = re.sub(r"<[^>]+>", "", text)
    text = _unescape(text)
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _flatten_link(label: str, href: str) -> str:
    plain = re.sub(r"<[^>]+>", "", label).strip()
    if not href or href == plain:
        return plain
    return f"{plain} ({href})"


def _unescape(text: str) -> str:
    return (
        text.replace("&lt;", "<")
        .replace("&gt;", ">")
        .replace("&quot;", '"')
        .replace("&#39;", "'")
        .replace("&amp;", "&")
    )


def _wrap(text: str, max_chars: int) -> list[str]:
    """Greedy wrap that breaks on the last space at or before the limit."""
    parts: list[str] = []
    remaining = text
    while len(remaining) > max_chars:
        window = remaining[:max_chars]
        cut = window.rfind(" ")
        # A single 5000-character word (a base64 blob, an unbroken id) still has to be cut.
        if cut <= 0:
            cut = max_chars
        parts.append(remaining[:cut].rstrip())
        remaining = remaining[cut:].lstrip()
    if remaining:
        parts.append(remaining)
    return parts


def _split_paragraph(paragraph: str, max_chars: int) -> list[str]:
    """Split one paragraph on line, then sentence, then whitespace boundaries."""
    if len(paragraph) <= max_chars:
        return [paragraph]
    chunks: list[str] = []
    buffer = ""
    for line in paragraph.split("\n"):
        candidate = f"{buffer}\n{line}" if buffer else line
        if len(candidate) <= max_chars:
            buffer = candidate
            continue
        if buffer:
            chunks.append(buffer)
            buffer = ""
        if len(line) <= max_chars:
            buffer = line
            continue
        for sentence in _SENTENCE_END.split(line):
            candidate = f"{buffer} {sentence}".strip() if buffer else sentence
            if len(candidate) <= max_chars:
                buffer = candidate
                continue
            if buffer:
                chunks.append(buffer)
            if len(sentence) <= max_chars:
                buffer = sentence
            else:
                wrapped = _wrap(sentence, max_chars)
                chunks.extend(wrapped[:-1])
                buffer = wrapped[-1] if wrapped else ""
    if buffer:
        chunks.append(buffer)
    return chunks


def _hard_split(text: str, max_chars: int) -> list[str]:
    """Last resort: cut on whitespace but never inside a URL or a ZWNJ-joined word."""
    if len(text) <= max_chars:
        return [text]
    urls = {match.group(0) for match in _URL.finditer(text)}
    parts: list[str] = []
    remaining = text
    while len(remaining) > max_chars:
        window = remaining[:max_chars]
        cut = -1
        for index in range(len(window) - 1, 0, -1):
            if window[index].isspace():
                cut = index
                break
        if cut <= 0:
            cut = max_chars
        candidate = remaining[:cut]
        # Never end a part in the middle of a URL or on a ZWNJ.
        offender = next(
            (url for url in urls if url in remaining and not _whole(candidate, url)), None
        )
        if offender is not None:
            start = remaining.index(offender)
            if 0 < start < cut:
                cut = start
        if candidate.endswith(ZWNJ):
            cut -= 1
        if cut <= 0:
            cut = max_chars
        parts.append(remaining[:cut].rstrip())
        remaining = remaining[cut:].lstrip()
    if remaining:
        parts.append(remaining)
    return parts


def _whole(candidate: str, url: str) -> bool:
    """True when the candidate either omits the URL or contains all of it."""
    position = candidate.find(url)
    if position < 0:
        return True
    return position + len(url) <= len(candidate)


def split_text(text: str, max_chars: int) -> list[str]:
    """Split plain text into parts of at most `max_chars`, preserving paragraph structure."""
    if max_chars < 100:
        raise ValueError("max_chars is too small to be useful")
    text = text.strip()
    if not text:
        return []
    if len(text) <= max_chars:
        return [text]
    parts: list[str] = []
    for paragraph in re.split(r"\n{2,}", text):
        if not paragraph.strip():
            continue
        parts.extend(_split_paragraph(paragraph.strip(), max_chars))
    # A paragraph split can still leave an oversized piece when a single line is enormous.
    final: list[str] = []
    for part in parts:
        final.extend(_hard_split(part, max_chars) if len(part) > max_chars else [part])
    return [part for part in final if part.strip()]


def _paginate(parts: list[str], max_chars: int) -> list[str]:
    """Add `(i/n)` when a message actually splits.

    The marker has to be reserved *before* splitting, otherwise the marker itself can push a full
    part over the platform's cap. So a long body is re-split against a budget that already excludes
    it, and the numbering is done once over the final list.
    """
    if len(parts) <= 1:
        return parts
    # The marker is at most "(99/99)" — reserve conservatively for up to three digits.
    reserve = len("(999/999)") + 1
    budget = max(50, max_chars - reserve)
    bodies = [part for part in parts if len(part) <= budget]
    if len(bodies) != len(parts):
        bodies = []
        for part in parts:
            bodies.extend(split_text(part, budget))
    total = len(bodies)
    if total <= 1:
        return bodies
    return [f"{body}\n({index}/{total})" for index, body in enumerate(bodies, start=1)]


def to_parts(markdown: str, max_chars: int, *, supports_markdown: bool = False) -> list[str]:
    """The entry point every caller uses: markdown report in, sendable messages out."""
    rendered = markdown if supports_markdown else to_plain_text(markdown)
    parts = split_text(rendered, max_chars)
    return _paginate(parts, max_chars)


@dataclass(frozen=True)
class Trimmed:
    """A text that was shortened to a cap, plus what was left out."""

    text: str
    truncated: bool


def first_paragraphs(markdown: str, max_chars: int) -> Trimmed:
    """Take the opening of a report up to `max_chars`, cut on a paragraph boundary.

    Used for the markdown *format* of a delivery: a summary that says the full text is in the panel,
    rather than an arbitrary character cut in the middle of a sentence.
    """
    plain = to_plain_text(markdown)
    if len(plain) <= max_chars:
        return Trimmed(plain, False)
    paragraphs = [block for block in re.split(r"\n{2,}", plain) if block.strip()]
    collected: list[str] = []
    size = 0
    for paragraph in paragraphs:
        if size + len(paragraph) + 2 > max_chars:
            break
        collected.append(paragraph)
        size += len(paragraph) + 2
    if not collected:
        # A single enormous first paragraph: fall back to a sentence-aware cut.
        collected = split_text(paragraphs[0], max_chars)[:1]
    return Trimmed("\n\n".join(collected), True)
