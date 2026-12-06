"""Render readable plain text and fit it to messenger message limits."""

from __future__ import annotations

import re
from dataclasses import dataclass
from urllib.parse import urljoin

from markdown_it import MarkdownIt
from markdown_it.tree import SyntaxTreeNode

ZWNJ = "\u200c"
_MARKDOWN = (
    MarkdownIt("commonmark", {"html": True, "linkify": False})
    .disable("html_block")
    .enable(["table", "strikethrough"])
)
_TOKEN = re.compile(r"\S+")
_SENTENCE_END = re.compile(r"""[.!?؟…]["'»”)]*$""")
_LIST_MARKER = re.compile(r"(?:•|\d+\.)")
_HTML_LINE_BREAK = re.compile(r"<(?:br\b[^>]*|/(?:p|div|li|tr))>", re.IGNORECASE)
# Preserve Persian ZWNJ, emoji joiners, and intentional direction marks.
_INVALID_CHARACTERS = re.compile(
    r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f\u202a-\u202e\ud800-\udfff\ufeff\ufffd]"
)
_BLANK_LINES = re.compile(r"\n(?:[ \t]*\n){2,}")


class UnbreakableText(ValueError):
    """A single token exceeds the text budget and needs a different delivery format."""


def clean_text(text: str) -> str:
    """Normalize line endings and remove invalid display characters from plain text."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    return _INVALID_CHARACTERS.sub("", text).strip()


def to_plain_text(markdown: str, *, base_url: str = "") -> str:
    """Render Markdown once, keeping the structure and the destinations of links."""
    source = clean_text(markdown)
    root = SyntaxTreeNode(_MARKDOWN.parse(source))
    rendered = _render(root, base_url)
    rendered = re.sub(r"[ \t]+$", "", rendered, flags=re.MULTILINE)
    return clean_text(_BLANK_LINES.sub("\n\n", rendered))


def _render(node: SyntaxTreeNode, base_url: str) -> str:
    match node.type:
        case "text" | "text_special" | "code_inline" | "fence" | "code_block":
            return node.content
        case "html_inline":
            return "\n" if _HTML_LINE_BREAK.fullmatch(node.content) else ""
        case "softbreak" | "hardbreak":
            return "\n"
        case "image" | "hr":
            return ""
        case "link":
            label = "".join(_render(child, base_url) for child in node.children).strip()
            href = str(node.attrGet("href") or "")
            if base_url and href.startswith("/") and not href.startswith("//"):
                href = urljoin(base_url, href)
            if not label or not href or href == label:
                return label or href
            return f"{label} ({href})"
        case "bullet_list" | "ordered_list":
            first = int(node.attrGet("start") or 1)
            items = []
            for index, child in enumerate(node.children, start=first):
                marker = "•" if node.type == "bullet_list" else f"{index}."
                body = _render(child, base_url).strip().replace("\n", "\n  ")
                if body:
                    items.append(f"{marker} {body}")
            return "\n".join(items)
        case "tr":
            return "  —  ".join(_render(child, base_url).strip() for child in node.children)
        case "table" | "thead" | "tbody":
            return "\n".join(_render(child, base_url) for child in node.children)
        case "root" | "blockquote" | "list_item":
            blocks = (_render(child, base_url).strip("\n") for child in node.children)
            separator = "\n" if node.type == "list_item" else "\n\n"
            return separator.join(block for block in blocks if block.strip())
        case _:
            return "".join(_render(child, base_url) for child in node.children)


def text_length(text: str) -> int:
    """Count UTF-16 units conservatively for platforms that count emoji as two characters."""
    return len(text.encode("utf-16-le")) // 2


def _split_point(text: str, max_chars: int) -> int:
    """Prefer nearby paragraph, line, and sentence breaks over word boundaries."""
    if max_chars <= 0:
        return 0
    prefix = text[:max_chars].encode("utf-16-le")[: max_chars * 2]
    char_limit = len(prefix.decode("utf-16-le", errors="ignore"))
    best = (0, 0)
    for token in _TOKEN.finditer(text, 0, char_limit + 1):
        end = token.end()
        if end > char_limit or not text[end].isspace():
            break
        if _LIST_MARKER.fullmatch(token.group()):
            continue
        if end < char_limit * 3 // 4:
            best = (0, end)
            continue
        next_token = _TOKEN.search(text, end)
        separator = text[end : next_token.start()] if next_token else text[end:]
        if separator.count("\n") > 1:
            rank = 3
        elif "\n" in separator:
            rank = 2
        else:
            rank = int(bool(_SENTENCE_END.search(token.group())))
        best = max(best, (rank, end))
    return best[1]


def _split_text(text: str, max_chars: int) -> list[str]:
    parts = []
    remaining = text
    while text_length(remaining) > max_chars:
        cut = _split_point(remaining, max_chars)
        if not cut:
            raise UnbreakableText("a token exceeds the messenger text budget")
        parts.append(remaining[:cut])
        remaining = remaining[cut:].lstrip()
    if remaining:
        parts.append(remaining)
    return parts


def split_text(text: str, max_chars: int) -> list[str]:
    """Split at semantic boundaries without cutting a word, link, or joined emoji."""
    if max_chars < 100:
        raise ValueError("max_chars is too small to be useful")
    return _split_text(clean_text(text), max_chars)


def to_parts(markdown: str, max_chars: int, *, supports_markdown: bool = False) -> list[str]:
    """Render Markdown and number the messages if the text needs more than one."""
    rendered = markdown if supports_markdown else to_plain_text(markdown)
    parts = split_text(rendered, max_chars)
    while len(parts) > 1:
        total = len(parts)
        budget = max_chars - len(f"\n({total}/{total})")
        parts = _split_text(clean_text(rendered), budget)
        if len(parts) <= total:
            return [f"{body}\n({index}/{len(parts)})" for index, body in enumerate(parts, 1)]
    return parts


@dataclass(frozen=True)
class Trimmed:
    """An excerpt and whether any of the original text was omitted."""

    text: str
    truncated: bool


def preview_text(text: str, max_chars: int) -> Trimmed:
    """Fit the opening into one message without cutting any token."""
    text = clean_text(text)
    if text_length(text) <= max_chars:
        return Trimmed(text, False)
    return Trimmed(text[: _split_point(text, max_chars)].rstrip(), True)


def with_footer(text: str, footer: str, max_chars: int) -> str:
    """Reserve space for a complete link or attachment notice before taking the excerpt."""
    excerpt = preview_text(text, max_chars - text_length(footer) - 2)
    if not excerpt.text:
        return footer
    return f"{excerpt.text}\n\n{footer}"


def first_paragraphs(markdown: str, max_chars: int) -> Trimmed:
    """Render Markdown and fit the opening into one message."""
    return preview_text(to_plain_text(markdown), max_chars)
