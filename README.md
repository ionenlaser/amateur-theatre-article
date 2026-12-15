# amateur-theatre-article

A Claude skill that turns a Wikidata QID for an amateur theatre group into a
neutral, referenced MediaWiki article, and proposes the matching Wikidata
statements in the same run. The statements go through the
[wikibase-ingest](https://gitlab.wikimedia.org/kristbaum/wikibase-ingest) pipeline: an ingest file per group,
every passage checked against the saved source text, every claim routed to a
direct or a curator batch. See [SKILL.md](SKILL.md) for the full instructions.

## Repository layout

| Path | Purpose |
| --- | --- |
| `SKILL.md` | Skill definition (frontmatter + instructions) |
| `references/` | Reference docs the skill loads on demand (`award-items.md` only when an award needs a new item), the routing policy (`policy.json`) and the cue words for `verify` (`cues.json`) |
| `scripts/save_source.py` | Saves a cited page as plain text, for the passage check |
| `amateur-theatre-article.skill` | Packaged skill, ready to upload |
| `theaterlist.csv` | List of theatre groups on Wikidata (not part of the skill) |
| `articles/` | Generated articles (`.wiki`), ready to paste into the wiki, with their feedback reports (`.report.md`), ingest files (`.ingest.json`), saved source texts (`sources/`), extra QuickStatements lines (`.extra.qs`) and reports (`.qs-report.md`); after `build_batches.py` the merged `000_all.ingest.json`, its `batches/` and the folder-wide `000_all.*` files. Folders up to `articles10/` hold hand-written `.qs` batches from before the pipeline |
| `build_batches.py` | Post-processing: merges the ingest files and writes the batches with wikibase-ingest (older folders: batch URLs and `000_all.*` files) |
| `archive_refs.py` | Post-processing: adds Internet Archive snapshots to references and QuickStatements batches |
| `upload_articles.py` | Uploads the articles to the wiki |

## Building the `.skill` file

A `.skill` file is a plain zip archive with `SKILL.md`, `references/` and
`scripts/` at the archive root. Rebuild it after editing any of them:

```sh
rm -f amateur-theatre-article.skill
zip -r amateur-theatre-article.skill SKILL.md references scripts -x '*/__pycache__/*'
```

The skill builds on the **wikibase-ingest** skill: install that one too. Its
command line needs a shell with network access and runs with `uv` if installed.

## Installing

### Claude.ai / Claude desktop app

1. Open **Settings → Capabilities** and make sure **Skills** is enabled.
2. Click **Upload skill** and choose `amateur-theatre-article.skill`.
3. To update the skill, delete the old version and upload the new file.

### Claude Code

Claude Code reads skills from folders instead of `.skill` files. Copy or symlink
this repository into a skills directory:

```sh
# for all your projects
ln -s "$PWD" ~/.claude/skills/amateur-theatre-article

# or for a single project only
mkdir -p /path/to/project/.claude/skills
ln -s "$PWD" /path/to/project/.claude/skills/amateur-theatre-article
```

Restart Claude Code; the skill then appears in the skills list.

## Archiving references and building the batches

After generating articles, run `archive_refs.py` to snapshot every cited web page
in the [Internet Archive](https://web.archive.org/) and add the snapshot links to
the articles and QuickStatements batches, then `build_batches.py` to build the
batch URLs. Both are separate steps, not part of the skill, and need only
Python 3 (standard library). Archiving needs archive.org S3 keys
(https://archive.org/account/s3.php):

```sh
export IA_ACCESS_KEY=… IA_SECRET_KEY=…
python3 archive_refs.py --dry-run   # list the URLs it would archive (no keys needed)
python3 archive_refs.py             # archive and update articles/ in place
python3 archive_refs.py articles/Foo.wiki other-folder/   # specific files or folders
python3 build_batches.py            # build the batch files of articles/
python3 build_batches.py other-folder/
```

For each `<ref>`, the script takes the first external link. Wikimedia links
(Wikipedia, Wikidata, …) are skipped, because those are cited with `oldid`
permalinks already. It asks Save Page Now for a capture (reusing one from the last
six months) and appends the result:

```mediawiki
<ref name="site">[https://example.de/ Über uns], Example e.V., retrieved 14 October 2026. [https://web.archive.org/web/20261014120000/https://example.de/ Archived] on 14 October 2026.</ref>
```

If a capture fails, it falls back to the most recent existing snapshot. URLs with
no snapshot at all are listed at the end, and the script exits with status 1.
Refs that already contain a `web.archive.org` link are skipped, so it's safe to
re-run. Requests are paced, so expect roughly 20–60 seconds per URL.

The skill writes each ingest file's sources with reference URL (P854) and
retrieved date (P813) only. `archive_refs.py` adds archive URL (P1065) and
archive date (P2960) to every source with a P854 and no P1065, reusing the
snapshot it took for the article, so every claim citing it carries them.
`build_batches.py` then, with the wikibase-ingest command line (from
`$WIKIBASE_INGEST`, the `PATH`, or the skill under `~/.claude/skills`):

1. merges every `<base>.ingest.json` of the folder into `000_all.ingest.json`;
2. runs `check`, `preflight --write` (live checks; statements already on the
   item become skips) and `next --urls`, which writes `batches/direct_NNN.qs`,
   `batches/curator_NNN.qs` with a review sheet `curator_NNN.md`, and their
   [QuickStatements 3.0](https://qs-dev.toolforge.org/) links (`.qs.url`);
3. collects every `<base>.extra.qs` (aliases, ranks, corrections the ingest
   format can't hold yet) into `000_all.extra.qs(.url)`;
4. rebuilds `000_all.qs-report.md` from the group reports.

Upload `000_all.extra.qs` first, then the direct batches, then the curator
batches after reading their review sheets. After each upload, read its report
back so claims waiting for new award items follow:

```sh
wikibase-ingest resolve articles/000_all.ingest.json batch-123-report.csv
wikibase-ingest report articles/000_all.ingest.json   # what is left
```

The state file `000_all.ingest.state.json` remembers what was written and
uploaded, so re-running `build_batches.py` after adding articles only writes
new batches. For folders with hand-written `.qs` files (from before the
pipeline), `build_batches.py` still writes the `## Batches` sections and the
`000_all.qs`, `000_all.award-items.qs` and `000_all.pending.qs` files.

## Uploading articles to the wiki

`upload_articles.py` creates one wiki page per `.wiki` file in a folder. The page
title is the file name with underscores as spaces (`Kellertheater_Hamburg.wiki` →
"Kellertheater Hamburg"). It logs in with your normal wiki account (no bot
password needed) and uses only the Python standard library.

```sh
python3 upload_articles.py                 # upload articles/, asks for username and password
WIKI_USER=Name WIKI_PASSWORD=… python3 upload_articles.py
python3 upload_articles.py --overwrite     # also replace pages that already exist
python3 upload_articles.py other-folder/ --summary "New article"
```

Pages that already exist are skipped unless you pass `--overwrite`. Run
`archive_refs.py` first, so the uploaded references include archive links.

## Requirements

- **Wikidata MCP connector**: the skill reads the Wikidata item through it.
  Enable it in Claude.ai under **Settings → Connectors**.
- **Web search / web fetch**: needed for researching the group online.
- **wikibase-ingest skill**: its command line checks the passages and writes
  the batches. It needs a shell with network access (Claude Code, or a
  terminal for `build_batches.py`).
