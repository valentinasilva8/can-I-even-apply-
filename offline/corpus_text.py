"""Turn a saved official page into text and chunks. No network."""
import re
from html.parser import HTMLParser

# Long rules (the proposed fee notice) are cut so they do not crowd out OPT and CPT pages.
MAX_PAGE_CHARS = 24000
TARGET_CHARS = 1400
OVERLAP_CHARS = 200
MIN_CHUNK_CHARS = 280

_SKIP_TAGS = {"script", "style", "noscript", "svg", "iframe", "nav", "footer", "form", "aside", "button"}
_BLOCK_TAGS = {"p", "li", "tr", "section", "h1", "h2", "h3", "h4", "br", "div"}
_HEADING_TAGS = {"h1", "h2", "h3", "h4"}
_WS = re.compile(r"[ \t]+")
_BLANKS = re.compile(r"\n{3,}")


class PageExtractor(HTMLParser):
    """Keep the visible text of the main column. Drop scripts and navigation."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.skip = 0
        self.parts = []
        self.title_parts = []
        self.h1_parts = []
        self._in_title = False
        self._in_h1 = False

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag in _SKIP_TAGS:
            self.skip += 1
            return
        if self.skip:
            return
        if tag == "title":
            self._in_title = True
        if tag == "h1":
            self._in_h1 = True
        if tag in _HEADING_TAGS:
            self.parts.append("\n\n## ")
        elif tag in _BLOCK_TAGS:
            self.parts.append("\n")
        if tag == "li":
            self.parts.append("- ")

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in _SKIP_TAGS:
            if self.skip:
                self.skip -= 1
            return
        if tag == "title":
            self._in_title = False
        if tag == "h1":
            self._in_h1 = False
        if tag in _BLOCK_TAGS or tag in _HEADING_TAGS:
            self.parts.append("\n")

    def handle_data(self, data):
        if self._in_title:
            self.title_parts.append(data)
        if self._in_h1 and not self.skip:
            self.h1_parts.append(data)
        if self.skip:
            return
        text = " ".join(data.split())
        if text:
            self.parts.append(text + " ")


_CHROME_PREFIXES = (
    "skip to main content",
    "an official website of the united states government",
    "here's how you know",
    "here’s how you know",
    "official websites use .gov",
    "a .gov website belongs",
    "secure .gov websites use https",
    "the .gov means",
    "federal government websites often end",
    "the site is secure",
    "the https:// ensures",
    "a lock",
    "share sensitive information only",
    "sign in",
    "create account",
    "español",
    "document headings",
    "document headings vary by document type",
)


def strip_chrome_lines(text: str) -> str:
    """Drop repeated agency-site banners. The article text stays."""
    kept = []
    for line in (text or "").splitlines():
        low = line.strip().lower()
        if low in {"-", "submenu", "back", "close"}:
            continue
        if any(low.startswith(prefix) for prefix in _CHROME_PREFIXES):
            continue
        kept.append(line)
    return "\n".join(kept)


def _drop_menus(text: str) -> str:
    """Drop blocks that are navigation lists. Keep headings and real paragraphs."""
    kept = []
    for block in re.split(r"\n\s*\n", text):
        lines = [line.strip() for line in block.splitlines() if line.strip()]
        if len(lines) >= 8:
            avg = sum(len(line) for line in lines) / len(lines)
            if avg < 45 and not any(len(line) > 120 for line in lines):
                continue
        if lines:
            kept.append("\n".join(lines))
    return "\n\n".join(kept)


_PHOTO_ALERT = re.compile(r"photos submitted to uscis must be unmounted", re.I)
_TITLE_BANNER = re.compile(
    r"\|\s*(uscis|study in the states|e-verify|ice|u\.s\. department of labor|flag\.dol\.gov)\s*$",
    re.I,
)


def _plain(line: str) -> str:
    return line.strip().lstrip("-#").strip().lower()


def strip_page_boilerplate(text: str) -> str:
    """Drop site headers, navigation, and the USCIS photo alert before a page is chunked.

    The saved page file stays as it was fetched. Only the text that becomes chunks changes.
    """
    kept = []
    skipping = None
    for line in (text or "").splitlines():
        raw = line.strip()
        low = _plain(raw)
        if not raw or raw in {"|", "##"}:
            continue
        if "branding:" in low and "navigation_" in low:
            continue
        if _PHOTO_ALERT.search(raw) or low.startswith("alert type"):
            continue
        if "skip to main content" in low:
            continue
        if low in {
            "official website of the department of homeland security",
            "translate this page",
            "sign in",
            "create account",
            "enroll",
            "login",
            "español",
            "sevis help hub",
        }:
            continue
        if low.startswith("last updated"):
            continue
        if low == "breadcrumb":
            skipping = "breadcrumb"
            continue
        if low.startswith("quick links"):
            skipping = "quick"
            continue
        if skipping == "breadcrumb":
            if raw.startswith("## ") and low != "breadcrumb":
                skipping = None
            elif raw.startswith("- ") or len(raw) < 80:
                continue
            else:
                skipping = None
        if skipping == "quick":
            if raw.startswith("- ") or raw in {"|"}:
                continue
            if len(raw) < 80 and not raw.endswith("."):
                continue
            skipping = None
        if _TITLE_BANNER.search(raw) and raw.count(".") == 0 and len(raw) < 240:
            continue
        kept.append(raw)
    return "\n".join(kept)


def _clean(text: str) -> str:
    lines = []
    for line in text.splitlines():
        line = _WS.sub(" ", line).strip()
        if line:
            lines.append(line)
    return strip_chrome_lines(_drop_menus(_BLANKS.sub("\n\n", "\n".join(lines)).strip()))


def extract_html(html: str) -> dict:
    """Return title and cleaned text from an HTML document."""
    parser = PageExtractor()
    parser.feed(html or "")
    parser.close()
    title = _WS.sub(" ", " ".join(parser.title_parts)).strip()
    if not title:
        title = _WS.sub(" ", " ".join(parser.h1_parts[:1])).strip()
    text = _clean("".join(parser.parts))
    truncated = False
    if len(text) > MAX_PAGE_CHARS:
        cut = text.rfind("\n", 0, MAX_PAGE_CHARS)
        text = text[: cut if cut > MAX_PAGE_CHARS // 2 else MAX_PAGE_CHARS].rstrip()
        truncated = True
    return {"title": title, "text": text, "truncated": truncated}


def _tighten_marks(text: str) -> str:
    """Join paragraph marks the eCFR renderer splits across tags, such as '( f )'."""
    return re.sub(r"\(\s+([0-9A-Za-z]+)\s+\)", r"(\1)", text or "")


def extract_ecfr_paragraph(html: str, paragraph: str) -> dict:
    """Text of one lettered paragraph from an eCFR section page.

    Section 214.2 is every nonimmigrant class. The corpus keeps paragraph (f),
    the student rules, and stops before the next letter. The 24,000-character
    page cap is not applied: that cut falls before practical training.
    """
    letter = (paragraph or "").strip().lower()
    if not re.fullmatch(r"[a-z]", letter):
        return {"title": "", "text": "", "truncated": False, "error": f"not a lettered paragraph: {paragraph}"}
    # The id is the lettered paragraph itself, not a deeper mark such as (a)(5)(ii)(F).
    opener = re.compile(rf'<div id="p-[^"(]+\({letter}\)">')
    match = opener.search(html or "")
    if not match:
        return {"title": "", "text": "", "truncated": False, "error": f"paragraph ({letter}) was not in the page"}
    nxt = re.compile(rf'<div id="p-[^"(]+\({chr(ord(letter) + 1)}\)">')
    nxt_match = nxt.search(html, match.end())
    fragment = html[match.start(): nxt_match.start() if nxt_match else len(html)]
    parser = PageExtractor()
    parser.feed(fragment)
    parser.close()
    text = _tighten_marks(_clean("".join(parser.parts)))
    title = ""
    for line in text.splitlines():
        if line.strip():
            title = line.strip()
            break
    return {"title": title[:300], "text": text, "truncated": False}


def render_page(page: dict) -> str:
    """Markdown file with the URL, title, and fetch date in front matter."""
    title = (page.get("title") or page["id"]).replace("\n", " ")
    lines = [
        "---",
        f"id: {page['id']}",
        f"source: {page['source']}",
        f"url: {page['url']}",
        f"title: {yaml_quote(title)}",
        f"fetch_date: {page['fetch_date']}",
        f"truncated: {str(bool(page.get('truncated'))).lower()}",
        "---",
        "",
        page.get("text") or "",
        "",
    ]
    return "\n".join(lines)


def yaml_quote(value: str) -> str:
    escaped = value.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'


def read_page(text: str) -> dict:
    """Parse a page file written by render_page."""
    if not text.startswith("---"):
        raise ValueError("page file is missing front matter")
    parts = text.split("---", 2)
    if len(parts) < 3:
        raise ValueError("page file front matter did not close")
    meta = {}
    for line in parts[1].splitlines():
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        meta[key.strip()] = unquote(value.strip())
    meta["text"] = parts[2].strip()
    meta["truncated"] = str(meta.get("truncated", "")).lower() == "true"
    return meta


def unquote(value: str) -> str:
    if len(value) >= 2 and value[0] == '"' and value[-1] == '"':
        return value[1:-1].replace('\\"', '"').replace("\\\\", "\\")
    return value


_REG_MARK = re.compile(r"(?<=\.)\s+(?=\(\d+\)|\([ivx]{1,6}\))")


def _regulation_pieces(paragraph: str) -> list[str]:
    """Break a long regulation at numbered and lettered marks so a rule is not cut mid-sentence."""
    if len(paragraph) <= TARGET_CHARS or paragraph.count("(") < 8:
        return [paragraph]
    parts = [part.strip() for part in _REG_MARK.split(paragraph) if part.strip()]
    return parts or [paragraph]


def _split_long(paragraph: str, limit: int) -> list[str]:
    if len(paragraph) <= limit:
        return [paragraph]
    sentences = re.split(r"(?<=[.!?])\s+", paragraph)
    out, buf = [], ""
    for sentence in sentences:
        if buf and len(buf) + 1 + len(sentence) > limit:
            out.append(buf)
            buf = sentence
        else:
            buf = f"{buf} {sentence}".strip()
        while len(buf) > limit:
            out.append(buf[:limit].rstrip())
            buf = buf[limit:].strip()
    if buf:
        out.append(buf)
    return out


def chunk_page(page: dict) -> list[dict]:
    """Split one page into chunks that each carry the page URL, title, and fetch date."""
    paragraphs = []
    source = strip_page_boilerplate(page.get("text") or "")
    for block in re.split(r"\n\s*\n", source):
        block = block.strip()
        if block:
            for piece in _regulation_pieces(block):
                paragraphs.extend(_split_long(piece, TARGET_CHARS))
    chunks = []
    buf = ""
    for paragraph in paragraphs:
        starts_rule = bool(re.match(r"^\(\d+\)", paragraph))
        if buf and starts_rule and len(buf) >= MIN_CHUNK_CHARS:
            chunks.append(buf.strip())
            buf = paragraph
            continue
        if buf and len(buf) + 2 + len(paragraph) > TARGET_CHARS:
            chunks.append(buf.strip())
            tail = buf[-OVERLAP_CHARS:] if len(buf) > OVERLAP_CHARS else buf
            buf = f"{tail}\n\n{paragraph}".strip()
        else:
            buf = f"{buf}\n\n{paragraph}".strip()
    if buf.strip():
        chunks.append(buf.strip())
    kept = []
    pending = ""
    for text in chunks:
        if pending:
            text = f"{pending}\n\n{text}".strip()
            pending = ""
        if len(text) < MIN_CHUNK_CHARS:
            if kept:
                kept[-1] = f"{kept[-1]}\n\n{text}".strip()
            else:
                pending = text
            continue
        kept.append(text)
    if pending:
        if kept:
            kept[-1] = f"{kept[-1]}\n\n{pending}".strip()
        else:
            kept.append(pending)
    return [
        {
            "id": f"{page['id']}-{n:03d}",
            "page_id": page["id"],
            "url": page["url"],
            "title": page.get("title") or page["id"],
            "fetch_date": page["fetch_date"],
            "text": text,
        }
        for n, text in enumerate(kept)
        if text.strip()
    ]
