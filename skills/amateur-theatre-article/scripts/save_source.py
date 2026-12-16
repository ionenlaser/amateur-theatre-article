"""Save a cited web page as plain text, for wikibase-ingest's passage check.

`wikibase-ingest verify` checks every claim's quote against the source text
(`sources.<id>.text_path` in the ingest file). Its HTML mode doesn't match quotes
across inline tags or `&nbsp;` yet, so pages are saved as plain text: one line
per paragraph, entities decoded, whitespace collapsed. Copy quotes from this file.

A near-empty page that forwards with <meta http-equiv="refresh"> (a splash page)
is followed, up to 3 times; the script then names the page the text comes from,
and that URL is the one to cite. In PDFs, words hyphenated across a line break
are joined again ("War-" + "te" -> "Warte"), so quotes match the running text.
Soft hyphens (U+00AD, invisible break hints some sites put in every word) are removed.
HTML pages end with a "links on this page" section: same-site links (to find
subpages without guessing URLs) and social-media profile links, as
"anchor | url" lines, so a profile link from the site can be quoted.

Each saved page is recorded in index.tsv in the same folder (id, URL to cite,
URL fetched, date saved), one row per id, so the URL behind a text is never
lost: an id saved again gets its row replaced.

An https URL whose certificate fails verification (expired, self-signed) is
retried once over plain http; the http URL is then the one recorded and cited.
The output folder is created if it doesn't exist.

Usage:
    python3 save_source.py URL OUT.txt
Exit code 0 on success, 1 when the page can't be fetched or has no text.
"""

import datetime
import fcntl
import html.parser
import re
import shutil
import ssl
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request
from pathlib import Path

USER_AGENT = "amateur-theatre-article/1.0 (source snapshot for citation checks)"
BLOCK = {
    "address", "article", "aside", "blockquote", "br", "dd", "div", "dl", "dt",
    "figcaption", "footer", "h1", "h2", "h3", "h4", "h5", "h6", "header", "hr",
    "li", "main", "nav", "ol", "p", "pre", "section", "table", "td", "th", "tr", "ul",
}
SKIP = {"script", "style", "noscript", "template", "svg", "head"}


class Text(html.parser.HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts, self.skip = [], 0
        self.links, self.href, self.anchor = [], None, []

    def handle_starttag(self, tag, attrs):
        if tag == "a" and dict(attrs).get("href"):
            self.href, self.anchor = dict(attrs)["href"], []
        if tag in SKIP:
            self.skip += 1
        elif tag in BLOCK:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag == "a" and self.href:
            self.links.append((self.href, re.sub(r"\s+", " ", "".join(self.anchor)).strip()))
            self.href = None
        if tag in SKIP:
            self.skip = max(0, self.skip - 1)
        elif tag in BLOCK:
            self.parts.append("\n")

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)
            if self.href:
                self.anchor.append(data)


LINKS_HEADER = "=== links on this page (added by save_source.py) ==="
SOCIAL = re.compile(r"(facebook|instagram|youtube|youtu\.be|tiktok|twitter|x\.com|mastodon|threads\.net|linkedin)", re.I)


def link_lines(links, base):
    """Same-site links (navigation, to find subpages) and social profiles, one per line."""
    host = urllib.parse.urlsplit(base).netloc.removeprefix("www.")
    seen, out = set(), []
    for href, anchor in links:
        if href.startswith(("mailto:", "tel:", "javascript:", "#")):
            continue
        url = urllib.parse.urljoin(base, href).split("#")[0]
        own = urllib.parse.urlsplit(url).netloc.removeprefix("www.") == host
        if url in seen or not (own or SOCIAL.search(urllib.parse.urlsplit(url).netloc)):
            continue
        seen.add(url)
        out.append(f"{anchor[:80]} | {url}" if anchor else url)
    return out[:200]


def html_to_text(markup, base=None):
    parser = Text()
    parser.feed(markup)
    lines = (re.sub(r"\s+", " ", l.replace("\xa0", " ").replace("\xad", "")).strip()
             for l in "".join(parser.parts).splitlines())
    text = "\n".join(l for l in lines if l) + "\n"
    links = link_lines(parser.links, base) if base else []
    return text + (f"\n{LINKS_HEADER}\n" + "\n".join(links) + "\n" if links else "")


# A hyphen at a line end before one of these is a dash or a shared ending ("Kinder- und Jugend").
KEEP_HYPHEN_BEFORE = {"und", "oder", "bzw", "bis", "sowie", "als", "wie", "an", "and", "or", "to"}


def join_hyphenated(lines):
    """Join words split across lines: "War-" + "te (im Format)" -> "Warte (im Format)"."""
    out = []
    for line in lines:
        prev = out[-1] if out else ""
        first = line.split(" ", 1)[0].rstrip(".,;:!?)")
        if (
            re.search(r"[a-zäöüß]-$", prev)
            and re.match(r"[a-zäöüß]", line)
            and first.lower() not in KEEP_HYPHEN_BEFORE
        ):
            word, _, rest = line.partition(" ")
            out[-1] = prev[:-1] + word
            if rest:
                out.append(rest)
        else:
            out.append(line)
    return out


def pdf_to_text(data):
    if not shutil.which("pdftotext"):
        sys.exit("PDF source, but pdftotext is not installed")
    with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
        f.write(data)
        f.flush()
        out = subprocess.run(["pdftotext", "-layout", f.name, "-"],
                             capture_output=True, check=True).stdout
    text = out.decode("utf-8", "replace").replace("\xad", "")
    lines = [l for l in (re.sub(r"\s+", " ", l).strip() for l in text.splitlines()) if l]
    return "\n".join(join_hyphenated(lines)) + "\n"


REFRESH = re.compile(
    r"""<meta[^>]+http-equiv=["']?refresh["']?[^>]*content=["']?\s*\d*\s*;\s*url=([^"'>\s]+)""", re.IGNORECASE
)


def fetch(url):
    """(data, content type, charset) of a URL; raises on failure."""
    # urllib only sends ASCII: percent-encode umlauts etc. (IRI -> URI), keep what is encoded already
    quoted = urllib.parse.quote(url, safe=":/?#[]@!$&'()*+,;=%~")
    req = urllib.request.Request(quoted, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = r.read()
        return data, r.headers.get("Content-Type", ""), r.headers.get_content_charset() or sniff_charset(data)


META_CHARSET = re.compile(rb"""<meta[^>]+charset=["']?([A-Za-z0-9_-]+)""", re.IGNORECASE)


def sniff_charset(data):
    """Charset from <meta charset> / http-equiv; else utf-8 if it decodes, else cp1252."""
    m = META_CHARSET.search(data[:5000])
    if m:
        return m.group(1).decode("ascii").lower()
    try:
        data.decode("utf-8")
        return "utf-8"
    except UnicodeDecodeError:
        return "cp1252"


INDEX_HEADER = "id\turl\tfetched\tsaved\n"


def record(out, cited, fetched):
    """Upsert the row of OUT's id in index.tsv next to it.

    Locked, so saves run in parallel (several calls in one batch) don't drop rows."""
    index = Path(out).parent / "index.tsv"
    sid = Path(out).stem
    with open(Path(out).parent / ".index.lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        rows = []
        if index.exists():
            rows = [l for l in index.read_text(encoding="utf-8").splitlines()[1:] if l and l.split("\t", 1)[0] != sid]
        rows.append("\t".join((sid, cited, fetched, datetime.date.today().isoformat())))
        index.write_text(INDEX_HEADER + "\n".join(sorted(rows)) + "\n", encoding="utf-8")


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    url, out = sys.argv[1:]
    start = url
    for _ in range(4):
        try:
            data, ctype, charset = fetch(url)
        except Exception as e:  # noqa: BLE001 - report any fetch failure the same way
            cert = isinstance(getattr(e, "reason", e), ssl.SSLCertVerificationError)
            if cert and url.startswith("https://"):
                plain = "http://" + url[len("https://"):]
                print(f"certificate error on {url}; retrying {plain}", file=sys.stderr)
                url = plain
                try:
                    data, ctype, charset = fetch(url)
                except Exception as e2:  # noqa: BLE001
                    print(f"could not fetch {url}: {e2}", file=sys.stderr)
                    return 1
            else:
                print(f"could not fetch {url}: {e}", file=sys.stderr)
                return 1
        if "pdf" in ctype or data[:5] == b"%PDF-":
            text = pdf_to_text(data)
            break
        if not ("html" in ctype or b"<html" in data[:2000].lower()):
            text = data.decode(charset, "replace")
            break
        markup = data.decode(charset, "replace")
        text = html_to_text(markup, url)
        target = REFRESH.search(markup)
        if not target or len(text.split(LINKS_HEADER)[0].strip()) >= 300:
            break
        nxt = urllib.parse.urljoin(url, target.group(1))
        if nxt == url:
            break
        print(f"{url} forwards to {nxt} (meta refresh); following", file=sys.stderr)
        url = nxt
    if url != start:
        print(f"text from {url}: cite that URL", file=sys.stderr)
    if len(text.split(LINKS_HEADER)[0].strip()) < 50:
        print(f"no text in {url} (script-rendered page?)", file=sys.stderr)
        return 1
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(text)
    # The page the text comes from is the one to cite (see the docstring).
    record(out, url, start)
    print(f"{out}: {len(text.splitlines())} lines")
    print(f"ledger id: {Path(out).stem}  (use exactly this on the SRC line)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
