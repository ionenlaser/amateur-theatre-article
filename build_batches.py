"""Build the QuickStatements batch files of article folders.

Run this after archive_refs.py, or after changing an ingest or .qs file by hand.

Folders with ingest files (<base>.ingest.json, the wikibase-ingest format):
  - merges them into 000_all.ingest.json (its state file, 000_all.ingest.state.json,
    keeps what was already uploaded, so a rerun only adds new batches),
  - runs `wikibase-ingest check`, `preflight --write` and `next`, which
    write batches/direct_NNN.qs and batches/curator_NNN.qs (with review sheets).
    Aliases, ranks and corrections are claims in the ingest files.
    Upload a .qs file in QuickStatements 3 (New batch, file upload); no batch URLs
    are written (long batches got split into several URLs).

Older folders with hand-written batches (<base>.qs, .award-items.qs, .pending.qs):
rewrites the "## Batches" section of each <base>.qs-report.md and rebuilds
000_all.qs, 000_all.award-items.qs and 000_all.pending.qs.

Both: rebuilds 000_all.qs-report.md from the group reports.

Curator game (on by default): the curator queue as a Como game. Added statements
routed to the curator go to the Como game "curator" (or --curator-game
NAME) instead of a curator batch; --no-curator-game turns it off. `como` writes
como/claims_<NAME>.json (Yes/No, one logged-in answer decides). Upload it to
Como without submitting the game for review (only you can play it), answer it,
then `wikibase-ingest como-sync 000_all.ingest.json <game URL>` and run this
script again: confirmed claims go into the next direct batch. Edits, aliases,
P159 switches and award items stay in the curator batches.

The wikibase-ingest command is taken from $WIKIBASE_INGEST, the PATH (run this
script with `uv run build_batches.py`: the project depends on wikibase-ingest), or
the wikibase-ingest skill under ~/.claude/skills (a warning says which version).

Usage:
    python3 build_batches.py [PATH ...]   # PATH: folders or files in them (default: articles)
"""

import argparse
import datetime as dt
import os
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

QS_SUFFIXES = (".award-items.qs", ".pending.qs", ".qs")
MERGED = "000_all.ingest.json"
KEEP = {"000_all.tasks.md", MERGED, "000_all.ingest.state.json"}


def qs_kind(path):
    """Return (base name, suffix) of a group's QuickStatements file, or None."""
    if path.name.startswith("000_"):
        return None
    for suffix in QS_SUFFIXES:
        if path.name.endswith(suffix):
            return path.name[: -len(suffix)], suffix
    return None


def group_files(folder, suffix):
    return sorted(
        p
        for p in folder.glob("*" + suffix)
        if (qs_kind(p) or (None, None))[1] == suffix
    )


def commands(path):
    return [l for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def placeholders(lines):
    return sorted(set(re.findall(r"Q<NEW: ([^>]+)>", "\n".join(lines))))


def creator_of(folder, label):
    """Return the award-items file whose CREATE block has this Lde label."""
    for p in group_files(folder, ".award-items.qs"):
        if f'LAST\tLde\t"{label}"' in p.read_text(encoding="utf-8"):
            return p.name
    return None


def update_report(folder, base):
    """Rewrite the "## Batches" section of <base>.qs-report.md from its batch files."""
    report = folder / (base + ".qs-report.md")
    if not report.exists():
        return
    out = []
    main = folder / (base + ".qs")
    awards = folder / (base + ".award-items.qs")
    pending = folder / (base + ".pending.qs")
    if main.exists() and (cmds := commands(main)):
        out.append(f"- Main batch: `{main.name}`, {len(cmds)} commands")
    if awards.exists() and (cmds := commands(awards)):
        n = sum(l == "CREATE" for l in cmds)
        out.append(f"- Award items: `{awards.name}`, {n} new items")
    if pending.exists() and (cmds := commands(pending)):
        for label in placeholders(cmds):
            creator = creator_of(folder, label)
            source = f" (created by `{creator}`)" if creator else ""
            out.append(
                f"- Pending: `{pending.name}`, {len(cmds)} lines waiting for: {label}{source}. "
                f'After running that batch, tell Claude "{label} is Q…" to fill in the placeholder.'
            )
    section = "## Batches\n" + "\n".join(out) + "\n\n" if out else ""
    text = report.read_text(encoding="utf-8")
    if re.search(r"^## Batches\n", text, re.MULTILINE):
        new_text = re.sub(
            r"^## Batches\n.*?(?=^## |\Z)",
            section,
            text,
            flags=re.MULTILINE | re.DOTALL,
        )
    elif m := re.search(r"^## ", text, re.MULTILINE):
        new_text = text[: m.start()] + section + text[m.start() :]
    else:
        new_text = text.rstrip("\n") + "\n\n" + section
    if new_text != text:
        report.write_text(new_text, encoding="utf-8")


def write_batch(folder, name, files):
    cmds = [l for p in files for l in commands(p)]
    (folder / name).write_text("\n".join(cmds) + "\n", encoding="utf-8")
    return len(cmds)


def find_cli():
    """Return the wikibase-ingest command as an argument list."""
    if cmd := os.environ.get("WIKIBASE_INGEST"):
        return shlex.split(cmd)
    if path := shutil.which("wikibase-ingest"):
        return [path]
    skills = Path.home() / ".claude" / "skills"
    found = sorted(skills.glob("**/wikibase-ingest/scripts/wikibase-ingest"))
    if found:
        cli = ["sh", str(found[-1])]
        version = subprocess.run([*cli, "--version"], capture_output=True, text=True, check=False).stdout.strip()
        print(
            f"warning: using the wikibase-ingest skill copy {found[-1]} ({version or 'unknown version'}); "
            "run `uv run build_batches.py` for the project's own version",
            file=sys.stderr,
        )
        return cli
    sys.exit(
        "wikibase-ingest not found: install the wikibase-ingest skill, or set "
        "WIKIBASE_INGEST to its scripts/wikibase-ingest"
    )


def run_cli(cli, *args):
    """Run a wikibase-ingest command, echo its output, return its exit code."""
    result = subprocess.run([*cli, *map(str, args)], capture_output=True, text=True, check=False)
    for line in (result.stdout + result.stderr).splitlines():
        print(f"    {line}")
    return result.returncode


def build_ingest(folder, cli, curator_game=None):
    """Merge the ingest files and write the batches that are ready. Return report lines."""
    ingests = sorted(
        p for p in folder.glob("*.ingest.json") if not p.name.startswith("000_")
    )
    if not ingests:
        return []
    merged = folder / MERGED
    print(f"  merging {len(ingests)} ingest files into {merged.name}")
    if run_cli(cli, "merge", merged, *ingests, "--force", "--project", f"Amateur Theatre Wiki: {folder.name}"):
        return [f"- `{MERGED}`: merge failed, see the output of build_batches.py"]
    steps = [("check",), ("preflight", "--write"), ("next",)]
    if curator_game:
        steps[1:1] = [("triage", "--curator-game", curator_game, "--write")]
        steps.append(("como",))
    for step in steps:
        print(f"  {step[0]}")
        if run_cli(cli, step[0], merged, *step[1:]):
            return [f"- `{MERGED}`: `{step[0]}` failed, see the output of build_batches.py"]
    for stale in (folder / "batches").glob("*.qs.url"):
        stale.unlink()
    out = []
    batches = sorted((folder / "batches").glob("*.qs"))
    for b in batches:
        n = len(commands(b))
        sheet = b.with_suffix(".md")
        review = f", review sheet `batches/{sheet.name}`" if sheet.exists() else ""
        out.append(f"- `batches/{b.name}`: {n} commands{review}")
    for game in sorted((folder / "como").glob("claims_*.json")) if curator_game else []:
        out.append(
            f"- Como game file `como/{game.name}`: upload it unlisted, play it, then "
            f"`wikibase-ingest como-sync {MERGED} <game URL>` and run build_batches.py again"
        )
    out.append(
        f"- After uploading a batch: `wikibase-ingest resolve {MERGED} <report.csv>`; "
        f"what still waits (claims on new award items): `wikibase-ingest report {MERGED}`"
    )
    return out


def rebuild_batches(folder, cli=None, curator_game=None):
    """Update every group report's batch links and rebuild the 000_all.* files."""
    bases = sorted({qs_kind(p)[0] for p in folder.glob("*.qs") if qs_kind(p)})
    for base in bases:
        update_report(folder, base)
    for p in folder.glob("000_all.*"):
        if p.name not in KEEP:
            p.unlink()
    main = group_files(folder, ".qs")
    awards = group_files(folder, ".award-items.qs")
    pending = group_files(folder, ".pending.qs")
    reports = sorted(
        p for p in folder.glob("*.qs-report.md") if not p.name.startswith("000_")
    )
    has_ingest = any(
        not p.name.startswith("000_") for p in folder.glob("*.ingest.json")
    )
    if not (main or awards or pending or reports or has_ingest):
        return
    out = [
        (
            f"# QuickStatements report: all groups\n\nGenerated {dt.date.today()} "
            f"from {len(reports)} group reports.\n\n## Batches"
        )
    ]
    if has_ingest:
        out += build_ingest(folder, cli or find_cli(), curator_game)
    if main:
        n = write_batch(folder, "000_all.qs", main)
        out.append(f"- Main batch: `000_all.qs`, {n} commands from {len(main)} groups")
        print(f"  {folder / '000_all.qs'}: {n} commands")
    if awards:
        n = write_batch(folder, "000_all.award-items.qs", awards)
        out.append(
            f"- Award items: `000_all.award-items.qs`, {n} commands from {len(awards)} groups"
        )
    if pending:
        cmds = [l for p in pending for l in commands(p)]
        (folder / "000_all.pending.qs").write_text(
            "\n".join(cmds) + "\n", encoding="utf-8"
        )
        out.append(
            f"- Pending: `000_all.pending.qs`, waiting for: {', '.join(placeholders(cmds))}. "
            'Run the award-items batch, then tell Claude "<award label> is Q…" to fill in the placeholders.'
        )
    for p in reports:
        text = p.read_text(encoding="utf-8").strip()
        out.append("\n" + re.sub(r"^(#+) ", r"#\1 ", text, flags=re.MULTILINE))
    (folder / "000_all.qs-report.md").write_text(
        "\n".join(out) + "\n", encoding="utf-8"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument(
        "paths",
        nargs="*",
        default=["articles"],
        help="folders, or files whose folder is rebuilt",
    )
    game = parser.add_mutually_exclusive_group()
    game.add_argument(
        "--curator-game",
        metavar="NAME",
        help="name of the Como game for the curator queue's added statements "
        "(default: curator; the game slug adds the folder)",
    )
    game.add_argument(
        "--no-curator-game",
        action="store_true",
        help="write all curator claims to curator batches, no Como game",
    )
    args = parser.parse_args()
    for folder in sorted(
        {p if p.is_dir() else p.parent for p in map(Path, args.paths)}
    ):
        print(folder)
        name = None if args.no_curator_game else (
            args.curator_game or "curator"
        )
        rebuild_batches(folder, curator_game=name)


if __name__ == "__main__":
    main()
