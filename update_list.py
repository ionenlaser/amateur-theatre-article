"""Set the `generated` flag of theaterlist.csv from the articles on disk, and
name the next theatres without an article.

A row counts as generated when its QID is in a `{{DynamicInfobox|qid=…}}` of
any articles*/*.wiki file. Rows already true stay true (early articles were
uploaded without a .wiki file here). Only the flag changes; everything else in
the file is written back as it was.

Usage:
    python3 update_list.py            # update the flags, show the next 5 rows
    python3 update_list.py --next 10  # show 10
    python3 update_list.py --dry-run  # only report
"""

import argparse
import csv
import io
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LIST = ROOT / "theaterlist.csv"
QID = re.compile(r"\{\{DynamicInfobox\s*\|\s*qid\s*=\s*(Q\d+)", re.IGNORECASE)


def written_qids():
    """QID -> first .wiki file that has it."""
    found = {}
    for path in sorted(ROOT.glob("articles*/*.wiki")):
        for qid in QID.findall(path.read_text(encoding="utf-8")):
            found.setdefault(qid.upper(), path.relative_to(ROOT))
    return found


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--next", type=int, default=5, help="how many open rows to show")
    parser.add_argument("--dry-run", action="store_true", help="don't write the file")
    args = parser.parse_args()

    text = LIST.read_text(encoding="utf-8")
    rows = list(csv.reader(io.StringIO(text)))
    header, body = rows[0], rows[1:]
    col = {name: i for i, name in enumerate(header)}
    found = written_qids()
    changed, open_rows = [], []
    for row in body:
        qid = row[col["Theater"]].rsplit("/", 1)[-1].upper()
        if row[col["generated"]] != "true" and qid in found:
            row[col["generated"]] = "true"
            changed.append(f"{qid} {row[col['TheaterLabel']]} ({found[qid]})")
        if row[col["generated"]] != "true" and not row[col["uploaded"]]:
            open_rows.append(f"{qid} {row[col['TheaterLabel']]} ({row[col['SitzLabel']]})")

    for line in changed:
        print(f"generated: {line}")
    if changed and not args.dry_run:
        out = io.StringIO()
        csv.writer(out, lineterminator="\n").writerows([header, *body])
        LIST.write_text(out.getvalue(), encoding="utf-8")
    print(f"{len(changed)} row(s) set to generated" + (" (dry run)" if args.dry_run and changed else ""))
    print(f"{len(open_rows)} row(s) without article; next:")
    for line in open_rows[: args.next]:
        print(f"  {line}")


if __name__ == "__main__":
    main()
