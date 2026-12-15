"""Save a cited web page as plain text, for wikibase-ingest's passage check.

`wikibase-ingest verify` checks every claim's quote against the source text
(`sources.<id>.text_path` in the ingest file). Its HTML mode doesn't match quotes
across inline tags or `&nbsp;` yet, so pages are saved as plain text: one line
per paragraph, entities decoded, whitespace collapsed. Copy quotes from this file.

Usage:
    python3 save_source.py URL OUT.txt
Exit code 0 on success, 1 when the page can't be fetched or has no text.
"""

import html.parser
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request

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

    def handle_starttag(self, tag, attrs):
        if tag in SKIP:
            self.skip += 1
        elif tag in BLOCK:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in SKIP:
            self.skip = max(0, self.skip - 1)
        elif tag in BLOCK:
            self.parts.append("\n")

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)


def html_to_text(markup):
    parser = Text()
    parser.feed(markup)
    lines = (re.sub(r"\s+", " ", l.replace("\xa0", " ")).strip()
             for l in "".join(parser.parts).splitlines())
    return "\n".join(l for l in lines if l) + "\n"


def pdf_to_text(data):
    if not shutil.which("pdftotext"):
        sys.exit("PDF source, but pdftotext is not installed")
    with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
        f.write(data)
        f.flush()
        out = subprocess.run(["pdftotext", "-layout", f.name, "-"],
                             capture_output=True, check=True).stdout
    text = out.decode("utf-8", "replace")
    lines = (re.sub(r"\s+", " ", l).strip() for l in text.splitlines())
    return "\n".join(l for l in lines if l) + "\n"


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    url, out = sys.argv[1:]
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            data = r.read()
            ctype = r.headers.get("Content-Type", "")
            charset = r.headers.get_content_charset() or "utf-8"
    except Exception as e:  # noqa: BLE001 - report any fetch failure the same way
        print(f"could not fetch {url}: {e}", file=sys.stderr)
        return 1
    if "pdf" in ctype or data[:5] == b"%PDF-":
        text = pdf_to_text(data)
    elif "html" in ctype or b"<html" in data[:2000].lower():
        text = html_to_text(data.decode(charset, "replace"))
    else:
        text = data.decode(charset, "replace")
    if len(text.strip()) < 50:
        print(f"no text in {url} (script-rendered page?)", file=sys.stderr)
        return 1
    with open(out, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"{out}: {len(text.splitlines())} lines")
    return 0


if __name__ == "__main__":
    sys.exit(main())
