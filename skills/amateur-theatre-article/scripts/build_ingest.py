#!/usr/bin/env python3
"""Expand a compact spec (<base>.spec.json) into <base>.ingest.json.

Usage: build_ingest.py <folder>/<base>.spec.json [--run]   → writes <folder>/<base>.ingest.json

--run then runs wikibase-ingest verify, verify --write, triage --write and check
(with this skill's cues.json and policy.json) and prints each claim's route.
The command is `uv run --project <repo> wikibase-ingest` when the skill sits in
the amateur-theatre-article repository, else `wikibase-ingest` from the PATH.

The spec saves writing the ingest file's boilerplate by hand: source snaks, the
`properties` table, datatypes, ASCII ids and claim ids are derived. Spec:

{
  "base": "Wentorfer_Bühne", "qid": "Q122842058", "label": "Wentorfer Bühne",
  "retrieved": "2026-12-16",
  "sources": {                       # ledger id -> [label, url] or [label, url, "dewiki"]
    "vhat": ["Wentorf, Verband Hamburger Amateurtheater", "https://vhat.info/wentorf"],
    "dewiki": ["German Wikipedia: X", "https://de.wikipedia.org/w/index.php?oldid=1", "dewiki"],
    "press": ["Headline, Paper", "https://…", null, "notext"]   # no saved text
  },
  "claims": [
    {"p": "P571", "v": "1979", "src": "vhat", "q": "Seit 1979.", "x": "field"},
    {"p": "P571", "v": "1979-05-12", "src": "x", "q": "…", "qual": {"P1013": "Q132555"}, "rank": "preferred"},
    {"p": "P2124", "v": 30, "when": "2019", "circa": true, "src": "wib79", "q": "ca. 30 Mitglieder"},
    {"p": "P159", "v": "Q552545", "src": "seidabei", "q": "…", "route": "curator", "why": "…"},
    {"p": "P159", "switch": "Q1055", "v": "Q552545", "hint": "…"},
    {"p": "P12012", "v": "292", "qual": {"P10604": "Q2515188", "P2378": "Q480865"}, "src": "impressum", "q": "…"},
    {"p": "P856", "v": "https://…", "qual": {"P407": "Q188"}},
    {"p": "P2003", "v": "handle", "route": "direct", "why": "Found by search: …"},
    {"term": "alias", "lang": "de", "v": "Old name"},
    {"term": "description", "lang": "en", "v": "amateur theatre group in X, Germany", "why": "…"},
    {"term": "sitelink", "site": "dewiki", "v": "Article title"}
  ]
}

Values: item properties take a QID; time values "YYYY", "YYYY-MM" or "YYYY-MM-DD"
(precision follows); "somevalue" for unknown; quantities a number; monolingual text
{"text": …, "lang": …} or a plain string (German). `x` = extraction (default prose),
`hint`, `route`/`why` (route_reason), `rank`, `id` (override the claim id) pass through.
The same property and value twice (one per source) gets ids suffixed with the src id.
"""
import json
import re
import shutil
import subprocess
import sys
import unicodedata
from pathlib import Path

PROPS = {
    "P31": ("instance of", "wikibase-item"), "P17": ("country", "wikibase-item"),
    "P101": ("field of work", "wikibase-item"), "P136": ("genre", "wikibase-item"),
    "P115": ("home venue", "wikibase-item"), "P740": ("location of formation", "wikibase-item"),
    "P159": ("headquarters location", "wikibase-item"), "P166": ("award received", "wikibase-item"),
    "P276": ("location", "wikibase-item"), "P361": ("part of", "wikibase-item"),
    "P407": ("language of work or name", "wikibase-item"), "P463": ("member of", "wikibase-item"),
    "P571": ("inception", "time"), "P576": ("dissolved, abolished or demolished date", "time"),
    "P580": ("start time", "time"), "P582": ("end time", "time"), "P585": ("point in time", "time"),
    "P749": ("parent organization", "wikibase-item"), "P1013": ("criterion used", "wikibase-item"),
    "P1027": ("conferred by", "wikibase-item"), "P1365": ("replaces", "wikibase-item"),
    "P1366": ("replaced by", "wikibase-item"), "P1448": ("official name", "monolingualtext"),
    "P1454": ("legal form", "wikibase-item"), "P1480": ("sourcing circumstances", "wikibase-item"),
    "P1686": ("for work", "wikibase-item"), "P1813": ("short name", "monolingualtext"),
    "P2124": ("member count", "quantity"), "P2121": ("prize money", "quantity"),
    "P2241": ("reason for deprecated rank", "wikibase-item"), "P2378": ("issued by", "wikibase-item"),
    "P2541": ("operating area", "wikibase-item"), "P2936": ("language used", "wikibase-item"),
    "P6375": ("street address", "monolingualtext"), "P10604": ("type of a register in Germany", "wikibase-item"),
    "P12012": ("record number (Germany)", "external-id"), "P14360": ("award category", "wikibase-item"),
    "P856": ("official website", "url"), "P2013": ("Facebook username", "external-id"),
    "P2003": ("Instagram username", "external-id"), "P2002": ("X username", "external-id"),
    "P2397": ("YouTube channel ID", "external-id"), "P11245": ("YouTube handle", "external-id"),
    "P4033": ("Mastodon address", "external-id"), "P7085": ("TikTok username", "external-id"),
    "P854": ("reference URL", "url"), "P813": ("retrieved", "time"), "P143": ("imported from Wikimedia project", "wikibase-item"),
    "P1065": ("archive URL", "url"), "P2960": ("archive date", "time"),
}
WIKIS = {"dewiki": "Q48183", "enwiki": "Q328", "ndswiki": "Q58679", "barwiki": "Q1055841"}


def ascii_key(s: str) -> str:
    for a, b in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("Ä", "Ae"), ("Ö", "Oe"), ("Ü", "Ue"), ("ß", "ss")):
        s = s.replace(a, b)
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^A-Za-z0-9_.:-]", "", s)


def slug(s) -> str:
    if re.fullmatch(r"Q\d+", str(s)):
        return str(s)
    s = ascii_key(str(s).lower().replace(" ", "-"))
    return re.sub(r"-+", "-", s).strip("-")[:60] or "x"


def time(v: str) -> dict:
    parts = v.split("-")
    y, m, d = (parts + ["00", "00"])[:3]
    return {"type": "time", "time": f"+{int(y):04d}-{m}-{d}T00:00:00Z", "precision": 8 + len(parts)}


def value(pid: str, v):
    if v == "somevalue":
        return {"type": "somevalue"}
    if pid not in PROPS:
        sys.exit(f"{pid} is not in build_ingest.py's PROPS table: add it (label, datatype)")
    dt = PROPS[pid][1]
    if dt == "wikibase-item":
        return {"type": "item", "id": v}
    if dt == "time":
        return time(v)
    if dt == "quantity":
        return {"type": "quantity", "amount": str(v)}
    if dt == "monolingualtext":
        return v if isinstance(v, dict) and "type" in v else {"type": "monolingualtext", **(v if isinstance(v, dict) else {"text": v, "lang": "de"})}
    return {"type": "string", "value": v}


def main(spec_path: str) -> None:
    sp = Path(spec_path)
    spec = json.loads(sp.read_text())
    base, key = spec["base"], ascii_key(spec["base"])
    subj = f"_:{key}"
    used = set()
    retrieved = time(spec["retrieved"])
    sources = {}
    for sid, (label, url, *rest) in spec["sources"].items():
        wiki = rest[0] if rest else None
        notext = len(rest) > 1 and rest[1] == "notext"
        if wiki:
            snaks = [{"property": "P143", "value": WIKIS[wiki]}]
            used.add("P143")
        else:
            snaks = [{"property": "P854", "value": {"type": "string", "value": url}},
                     {"property": "P813", "value": retrieved}]
            used |= {"P854", "P813"}
        src = {"label": label, "url": url, "snaks": snaks}
        if not notext:
            text_path = f"sources/{base}/{sid}.txt"
            if not (sp.parent / text_path).exists():
                have = sorted(p.stem for p in (sp.parent / f"sources/{base}").glob("*.txt"))
                sys.exit(f"source {sid!r}: {text_path} does not exist (source ids = saved file names: {', '.join(have)}); "
                         "mark a source without text with [label, url, null, \"notext\"]")
            src |= {"text_path": text_path, "markup": "none"}
        sources[f"src:{key}:{sid}"] = src
    claims = []
    for c in spec["claims"]:
        out = {}
        if c.get("term") == "sitelink":
            out = {"id": c.get("id") or f"{key}:sitelink:{c['site']}", "subject": subj,
                   "term": "sitelink", "site": c["site"], "value": {"type": "string", "value": c["v"]},
                   "route_reason": c.get("why", "Article about the group on this wiki; the item has no sitelink to it."),
                   "hint": c.get("hint", c.get("why", "Article about the group on this wiki."))}
        elif "term" in c:
            out = {"id": c.get("id") or f"{key}:{c['term']}:{c['lang']}:{slug(c['v'])}", "subject": subj,
                   "term": c["term"], "value": {"type": "monolingualtext", "text": c["v"], "lang": c["lang"]},
                   "route_reason": c.get("why", "Name used by the group's sources."),
                   "hint": c.get("hint", c.get("why", "Name used by the group's sources."))}
        else:
            pid = c["p"]
            used.add(pid)
            val = value(pid, c["v"])
            vslug = slug(c["v"] if not isinstance(c["v"], dict) else c["v"]["text"])
            if "when" in c:
                vslug += f"-{slug(c['when'])}"
            if "switch" in c:
                out = {"id": c.get("id") or f"{key}:{pid}:switch-{c['switch']}-{c['v']}", "subject": subj,
                       "property": pid, "action": "switch_value", "old_value": c["switch"], "value": val}
            else:
                out = {"id": c.get("id") or f"{key}:{pid}:{vslug}", "subject": subj, "property": pid, "value": val}
            quals = []
            if "when" in c:
                quals.append({"property": "P585", "value": time(str(c["when"]))}); used.add("P585")
            if c.get("circa"):
                quals.append({"property": "P1480", "value": {"type": "item", "id": "Q5727902"}}); used.add("P1480")
            for qp, qv in (c.get("qual") or {}).items():
                for one in (qv if isinstance(qv, list) else [qv]):
                    quals.append({"property": qp, "value": value(qp, one)}); used.add(qp)
            if quals:
                out["qualifiers"] = quals
            if "src" in c:
                out["reference"] = {"source": f"src:{key}:{c['src']}"}
                out["extraction"] = c.get("x", "prose")
            if "q" in c:
                out["quote"] = c["q"]
        for k_in, k_out in (("rank", "rank"), ("hint", "hint"), ("route", "route"), ("why", "route_reason")):
            if k_in in c:
                out[k_out] = c[k_in]
        if "route" in out and "route_reason" not in out and "hint" in out:
            out["route_reason"] = out["hint"]  # a hand-set route needs a reason; the hint says it
        claims.append(out)
    ids = [c["id"] for c in claims]
    dups = {i for i in ids if ids.count(i) > 1}
    # The same value from a second source: suffix the generated id with the source id.
    for c, raw in zip(claims, spec["claims"]):
        if c["id"] in dups and "id" not in raw and "src" in raw:
            c["id"] += f":{raw['src']}"
    ids = [c["id"] for c in claims]
    dups = {i for i in ids if ids.count(i) > 1}
    if dups:
        sys.exit(f"duplicate claim ids: {sorted(dups)} (give one an explicit \"id\")")
    ingest = {
        "format": "wikibase-ingest", "version": 2, "id": key,
        "project": f"Amateur Theatre Wiki: {spec['label']} ({spec['qid']})", "language": "en",
        "sources": sources,
        "properties": {p: {"label": PROPS[p][0], "datatype": PROPS[p][1]} for p in sorted(used)},
        "source_entities": {subj: {"kind": "theatre group", "status": "match", "qid": spec["qid"],
                                   "labels": {"de": spec["label"]}, "route_reason": "The input QID of this article."}},
        "claims": claims,
    }
    out = sp.with_name(sp.name.replace(".spec.json", ".ingest.json"))
    out.write_text(json.dumps(ingest, ensure_ascii=False, indent=1) + "\n")
    print(f"wrote {out} ({len(claims)} claims, {len(sources)} sources)")


def run_checks(ingest: Path) -> int:
    skill = Path(__file__).resolve().parents[1]
    repo = skill.parents[1]
    if (repo / "pyproject.toml").exists() and shutil.which("uv"):
        wi = ["uv", "run", "--quiet", "--project", str(repo), "wikibase-ingest"]
    elif shutil.which("wikibase-ingest"):
        wi = ["wikibase-ingest"]
    else:
        sys.exit("wikibase-ingest not found; run the checks by hand (references/wikidata.md)")
    refs = skill / "references"
    cues, policy = ["--cues", str(refs / "cues.json")], ["--policy", str(refs / "policy.json")]
    out = subprocess.run(wi + ["verify", str(ingest)] + cues, capture_output=True, text=True)
    print("verify:", (out.stdout.strip().splitlines() or [out.stderr.strip()])[-1])
    data = json.loads(ingest.read_text())
    for c in data["claims"]:
        bad = [e["summary"] for e in c.get("evidence", []) if e.get("status") == "failed" or e.get("polarity") == "-"]
        if bad:
            print(f"  FAILED {c['id']}: {'; '.join(bad)}")
    for step in (["verify", str(ingest)] + cues + ["--write"], ["triage", str(ingest)] + policy + ["--write"], ["check", str(ingest)]):
        out = subprocess.run(wi + step, capture_output=True, text=True)
        all_lines = (out.stdout + out.stderr).strip().splitlines()
        lines = [l for l in all_lines if "ERROR" in l] + all_lines[-1:]
        print(f"{step[0]}:", " | ".join(lines))
        if out.returncode:
            return out.returncode
    for c in json.loads(ingest.read_text())["claims"]:
        print(f"  {c.get('route', '?'):8} {c['id']}  {c.get('route_reason', '')[:90]}")
    return 0


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--run"]
    if len(args) != 1 or not args[0].endswith(".spec.json"):
        sys.exit(__doc__)
    main(args[0])
    if "--run" not in sys.argv:
        print("note: the ingest file is now unverified and untriaged (earlier results are gone); "
              "rerun with --run before build_batches.py", file=sys.stderr)
    else:
        sys.exit(run_checks(Path(args[0]).with_name(Path(args[0]).name.replace(".spec.json", ".ingest.json"))))
