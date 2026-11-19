"""Turn HTML from the web into plain text for a reader or a model."""

from html.parser import HTMLParser
from typing import override

# Tags that sit inside a sentence. Every other tag separates words, like a paragraph break.
INLINE_TAGS = {
    "a",
    "b",
    "code",
    "em",
    "i",
    "mark",
    "s",
    "small",
    "span",
    "strong",
    "sub",
    "sup",
    "u",
}
# Tags whose contents are never text for a reader.
HIDDEN_TAGS = {"script", "style"}


class _TextCollector(HTMLParser):
    """Collects the readable text of an HTML fragment."""

    def __init__(self) -> None:
        super().__init__()
        self.pieces: list[str] = []
        self._hidden = False

    @override
    def handle_starttag(self, tag, attrs):
        if tag in HIDDEN_TAGS:
            self._hidden = True
        elif tag not in INLINE_TAGS:
            self.pieces.append(" ")

    @override
    def handle_endtag(self, tag):
        if tag in HIDDEN_TAGS:
            self._hidden = False
        elif tag not in INLINE_TAGS:
            self.pieces.append(" ")

    @override
    def handle_data(self, data):
        if not self._hidden:
            self.pieces.append(data)


def plain_text(html: str) -> str:
    """Return the words of an HTML fragment, without tags, scripts or extra spaces.

    Many feeds end a post with "The post <title> appeared first on <site>." That line is dropped.
    """
    collector = _TextCollector()
    collector.feed(html)
    collector.close()
    text = " ".join("".join(collector.pieces).split())
    for opening in ("The post ", "The article "):
        body, found, rest = text.rpartition(opening)
        if found and " appeared first on " in rest and rest.endswith("."):
            return body.rstrip()
    return text


class _ParagraphCollector(_TextCollector):
    """Collects only the text inside <p> tags: the story, not the menus around it."""

    def __init__(self) -> None:
        super().__init__()
        self._paragraphs = 0

    @override
    def handle_starttag(self, tag, attrs):
        if tag == "p":
            self._paragraphs += 1
        super().handle_starttag(tag, attrs)

    @override
    def handle_endtag(self, tag):
        if tag == "p":
            self._paragraphs = max(0, self._paragraphs - 1)
        super().handle_endtag(tag)

    @override
    def handle_data(self, data):
        if self._paragraphs:
            super().handle_data(data)


def page_text(html: str) -> str:
    """Return the paragraphs of a whole web page, without navigation, scripts or footers."""
    collector = _ParagraphCollector()
    collector.feed(html)
    collector.close()
    return " ".join("".join(collector.pieces).split())
