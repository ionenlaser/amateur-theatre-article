#!/usr/bin/env python3
"""Check Wikipedia link targets and fetch revision ids in one call.

Usage:
  wp_check.py links "Low German" "Volksstück" "Hanover"        # enwiki targets
  wp_check.py revids de "Kellertheater Hamburg" "Other Title"  # oldid permalinks

`links` prints one line per title: OK, REDIRECT -> target, DISAMBIG or MISSING.
`revids` prints the permalink URL for each existing title.
Titles are URL-encoded properly (umlauts, apostrophes), up to 50 per call.
"""
import json
import sys
import urllib.parse
import urllib.request

UA = "amateur-theatre-article/1.0 (wp_check.py)"


def api(lang: str, params: dict) -> dict:
    params = {**params, "format": "json", "formatversion": "2"}
    url = f"https://{lang}.wikipedia.org/w/api.php?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def links(titles: list[str]) -> int:
    q = api("en", {"action": "query", "titles": "|".join(titles), "redirects": 1,
                   "prop": "pageprops", "ppprop": "disambiguation"})["query"]
    norm = {n["from"]: n["to"] for n in q.get("normalized", [])}
    redir = {r["from"]: r["to"] for r in q.get("redirects", [])}
    pages = {p["title"]: p for p in q["pages"]}
    bad = 0
    for t in titles:
        n = norm.get(t, t)
        target = redir.get(n, n)
        p = pages.get(target, {})
        if p.get("missing"):
            status = "MISSING"; bad += 1
        elif "disambiguation" in p.get("pageprops", {}):
            status = f"DISAMBIG {target}"; bad += 1
        elif target != n:
            status = f"REDIRECT -> {target}"
        else:
            status = "OK"
        print(f"{status}\t{t}")
    return 1 if bad else 0


def revids(lang: str, titles: list[str]) -> int:
    q = api(lang, {"action": "query", "titles": "|".join(titles), "redirects": 1,
                   "prop": "revisions", "rvprop": "ids"})["query"]
    for p in q["pages"]:
        if p.get("missing"):
            print(f"MISSING\t{p['title']}")
            continue
        rev = p["revisions"][0]["revid"]
        t = urllib.parse.quote(p["title"].replace(" ", "_"))
        print(f"https://{lang}.wikipedia.org/w/index.php?title={t}&oldid={rev}\t{p['title']}")
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 3 or sys.argv[1] not in ("links", "revids"):
        sys.exit(__doc__)
    if sys.argv[1] == "links":
        sys.exit(links(sys.argv[2:]))
    sys.exit(revids(sys.argv[2], sys.argv[3:]))
