import html
from html.parser import HTMLParser
import re
from urllib.parse import urlsplit


ALLOWED_TAGS = {
    "a", "blockquote", "br", "code", "em", "h2", "h3", "h4", "h5", "hr",
    "li", "ol", "p", "pre", "strong", "table", "tbody", "td", "th", "thead",
    "tr", "ul",
}
VOID_TAGS = {"br", "hr"}
DROP_CONTENT_TAGS = {
    "embed", "iframe", "math", "object", "script", "style", "svg", "template",
}


def _safe_href(value):
    value = value.strip()
    if not value or value.startswith("//") or "\\" in value:
        return None
    if any(ord(character) < 32 or ord(character) == 127 for character in value):
        return None

    try:
        scheme = urlsplit(value).scheme.lower()
    except ValueError:
        return None
    if scheme and scheme not in {"http", "https"}:
        return None
    return value


class _BlogHTMLSanitizer(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.output = []
        self.open_tags = []
        self.suppressed_tags = []

    def handle_starttag(self, tag, attrs):
        if self.suppressed_tags:
            if tag not in VOID_TAGS:
                self.suppressed_tags.append(tag)
            return
        if tag in DROP_CONTENT_TAGS:
            self.suppressed_tags.append(tag)
            return
        if tag not in ALLOWED_TAGS:
            return

        safe_attrs = []
        for name, value in attrs:
            if value is None:
                continue
            if tag == "a" and name == "href":
                href = _safe_href(value)
                if href is not None:
                    safe_attrs.append(f'href="{html.escape(href, quote=True)}"')
            elif tag == "a" and name == "title":
                safe_attrs.append(f'title="{html.escape(value, quote=True)}"')
            elif tag in {"td", "th"} and name in {"colspan", "rowspan"} and re.fullmatch(r"\d{1,2}", value):
                safe_attrs.append(f'{name}="{value}"')

        attributes = f" {' '.join(safe_attrs)}" if safe_attrs else ""
        self.output.append(f"<{tag}{attributes}>")
        if tag not in VOID_TAGS:
            self.open_tags.append(tag)

    def handle_startendtag(self, tag, attrs):
        if tag in DROP_CONTENT_TAGS:
            return
        self.handle_starttag(tag, attrs)
        if tag in self.open_tags:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if self.suppressed_tags:
            if tag in self.suppressed_tags:
                index = len(self.suppressed_tags) - 1 - self.suppressed_tags[::-1].index(tag)
                del self.suppressed_tags[index:]
            return
        if tag not in self.open_tags:
            return

        index = len(self.open_tags) - 1 - self.open_tags[::-1].index(tag)
        while len(self.open_tags) > index:
            self.output.append(f"</{self.open_tags.pop()}>")

    def handle_data(self, data):
        if not self.suppressed_tags:
            self.output.append(html.escape(data, quote=False))

    def get_html(self):
        while self.open_tags:
            self.output.append(f"</{self.open_tags.pop()}>")
        return "".join(self.output)


def sanitize_blog_html(content):
    parser = _BlogHTMLSanitizer()
    parser.feed(content)
    parser.close()
    return parser.get_html()
