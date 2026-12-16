#!/usr/bin/env python3
"""Look for other Wikidata items with the same name as each given item.

    python3 dup_check.py Q122927607 [Q… …]

For each QID: its de/en label and aliases are searched with wbsearchentities;
every other item whose label or alias matches (case and hyphen insensitive)
whose description looks like a theatre or association is printed with its description and dewiki/enwiki sitelinks. A hit that holds
a Wikipedia sitelink while the row item has none is a likely duplicate: propose
a merge into it (qs-report) instead of adding a sitelink.
"""
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

API = "https://www.wikidata.org/w/api.php"
UA = "amateur-theatre-article/dup_check (Wikidata duplicate check)"


THEATRE = re.compile(r"theat|bühne|buehne|ensemble|kompanie|company|troupe|figur|puppe|puppet|tanz|dance|"
                     r"kultur|cultur|kabarett|cabaret|spiel|verein|association", re.I)


def get(params, tries=5):
    url = API + "?" + urllib.parse.urlencode({**params, "format": "json", "maxlag": 5})
    for n in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=30) as r:
                time.sleep(0.5)
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code != 429 or n == tries - 1:
                raise
            time.sleep(int(e.headers.get("Retry-After") or 5 * (n + 1)))


def norm(s):
    return re.sub(r"[\s\-–_.]+", " ", s.lower()).strip()


def entities(ids):
    out = {}
    for i in range(0, len(ids), 50):
        out.update(get({"action": "wbgetentities", "ids": "|".join(ids[i:i + 50]),
                        "props": "labels|aliases|descriptions|sitelinks"})["entities"])
    return out


def names(e):
    ns = {v["value"] for v in e.get("labels", {}).values()}
    ns |= {a["value"] for al in e.get("aliases", {}).values() for a in al}
    return ns


def describe(e):
    d = e.get("descriptions", {})
    desc = (d.get("de") or d.get("en") or {}).get("value", "")
    sl = [f"{k}:{v['title']}" for k, v in e.get("sitelinks", {}).items() if k in ("dewiki", "enwiki")]
    return desc, sl


def main(qids):
    rows = entities(qids)
    for q in qids:
        e = rows.get(q, {})
        own = names(e)
        keys = {norm(n) for n in own}
        hits = set()
        for n in own:
            for lang in ("de", "en"):
                for h in get({"action": "wbsearchentities", "search": n, "language": lang,
                              "uselang": lang, "type": "item", "limit": 20}).get("search", []):
                    if h["id"] != q and norm(h.get("match", {}).get("text", h.get("label", ""))) in keys:
                        hits.add(h["id"])
        label = (e.get("labels", {}).get("de") or e.get("labels", {}).get("en") or {}).get("value", "?")
        _, own_sl = describe(e)
        if not hits:
            print(f"{q}\t{label}\tno other item with this name")
            continue
        shown = 0
        for h, he in entities(sorted(hits)).items():
            desc, sl = describe(he)
            if not THEATRE.search(desc):
                continue  # same word, other kind of thing (street, film, language …)
            shown += 1
            flag = "LIKELY DUPLICATE" if sl and not own_sl else "check"
            print(f"{q}\t{label}\t{flag}\t{h}\t{desc}\t{' '.join(sl) or '-'}")
        if not shown:
            print(f"{q}\t{label}\tno theatre-like item with this name ({len(hits)} other hits)")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1:])
