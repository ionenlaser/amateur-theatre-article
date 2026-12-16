---
name: amateur-theatre-article
description: >-
  Create a neutral, referenced MediaWiki article about an amateur theatre group
  from a Wikidata QID. Use whenever the user gives a Q-id (e.g. "Q1747746") and
  wants a wiki article, page, or stub about a theatre troupe / ensemble / Bühne /
  Theaterverein / Laienspielgruppe / Speeldeel, or says "write the Amateur
  Theatre Wiki page for this troupe" or "turn this QID into a wiki article".
  Reads the Wikidata item, researches the group online, and outputs MediaWiki
  markup with {{DynamicInfobox|qid=...}} and {{AIGenerated}}, enwiki interwiki
  links for generic topics, and local links for amateur-theatre topics. Then
  writes referenced Wikidata statements (inception, awards, member counts,
  social media) as a wikibase-ingest ingest file, with every passage checked
  against the saved source text. Trigger even when templates are not named. Do
  NOT use for general Wikidata reconciliation or authority-file lookups
  (normdata-search) or the Baroque ceiling-painting corpus (deckenmalerei-lab).
---

# Amateur Theatre Wiki article from a Wikidata QID

Input: one QID. `<base>` = the group's name with spaces as underscores
(`Kellertheater_Hamburg`). Output, all in one folder:

| File | Written in | Spec |
|---|---|---|
| `<base>.wiki` | Step 3 | `references/article-format.md` |
| `<base>.report.md` | Step 4 | `references/report-format.md` |
| `sources/<base>/<id>.txt` | Step 2 | the cited pages as plain text |
| `<base>.ingest.json`, `<base>.qs-report.md` | Step 5 | `references/wikidata.md`; awards needing a new item: `references/award-items.md` |

`{{DynamicInfobox}}` renders the item's structured data on the wiki. The article
adds prose, context and citations; it does not re-key the infobox.

**Division of labour.** The Wikidata statements go through the
**wikibase-ingest** skill's pipeline: its ingest file format, `verify`
(passages against the saved source texts, statements against the live item),
`triage`, `check`, and later `preflight`, `next` and `resolve` for the batches.
This skill adds the theatre-group data model, the fixed QIDs, the routing policy
(`references/policy.json`) and the cue words (`references/cues.json`). For
formats and tool behaviour, wikibase-ingest wins; for what a theatre group's
item gets, this skill does. `wi` = `sh <wikibase-ingest skill dir>/scripts/wikibase-ingest`;
`<skill>` = this skill's folder.

## Working rules

- Run Steps 1–6 in one go. Stop only at the ⛔ points.
- Read each reference file once, when its step starts. Don't re-read files.
- Send independent calls in parallel (searches, fetches, lookups).
- Never fetch the same URL or run the same query twice.
- Record facts in the **ledger** (below) as you find them. Steps 3–5 work from
  the ledger, not from memory or new research.
- Where a rule gives a default, apply it and move on. Put open doubts in the
  report; don't keep weighing them.
- Never invent facts, dates, titles, QIDs or PIDs.
- The research shows the item is not quite an amateur group (a professional
  ensemble that runs amateur groups, a venue, a festival)? Write the article about
  what the sources describe, say it plainly in the lead, put a "Scope" line first
  under "Data conflicts" in the report, and propose a corrected description in
  Step 5. Stop only for the cases in Step 1. Members of the Landeszentrum Freies
  Theater Sachsen-Anhalt (LanZe) and similar "freie Theater" associations are
  often professional independent companies: check the scope early.

**Ledger**: keep it terse, one line per source, plus one line per problem:

```
SRC chronik | https://…/chronik | Chronik | Theatergruppe X e. V. | founded 1951; e. V. 1962; 117 members (2019); plays 1951–2024 | text
SRC press1  | https://…/artikel | 70 Jahre … | Kreiszeitung, 12 Mar 2021 | founded 1950 (!); Kulturpreis Achim 2018 for "Krug" | no text: paywall
SOCIAL facebook.com/xyz ; instagram.com/xyz ; youtube.com/@xyz   (from site footer)
SOCIAL instagram.com/xyz_theater   (search: name "Theatergruppe X"; place "Achim" in bio; posts "Krug" 2024)
PROBLEM conflict | founding 1951 (chronik) vs 1950 (press1)
PROBLEM error    | https://…/archiv 404
PROBLEM weak     | venue only on own site
PROBLEM lead     | Festschrift 2001, print only
PROBLEM scope    | professional one-person company, not an amateur group (own site: "professionelle Künstler")
PROBLEM status   | undated farewell notice on the site; performances still documented 2019
PROBLEM unread   | press2 paywalled; cited for the 2015 premiere from the teaser
```

The `SRC` id doubles as the name of the source's saved text,
`sources/<base>/<id>.txt`; the last field says whether it was saved.

**Write the ledger to disk** as you go: append each line to
`sources/<base>/ledger.txt` the moment it is written, not at the end. A
session or subagent that stops early leaves its finds there, and the next
run continues from that file instead of researching again. `save_source.py`
also records each saved page's URL in `sources/<base>/index.tsv`
(`id`, URL cited, URL fetched, date).

## Step 1 — Read the Wikidata item

1. Load the Wikidata MCP tools once with `tool_search` (e.g. "wikidata get
   statements"). Use the MCP only for Wikidata; web research uses
   `web_search` / `web_fetch`.
2. Call `get_statements(entity_id=<QID>, include_external_ids=true)`. Keep the
   result: Step 5 reuses it.
3. Fetch the sitelinks:
   `https://www.wikidata.org/w/api.php?action=wbgetentities&ids=<QID>&props=sitelinks&format=json`
4. Note: name, description, aliases, P31, P856 (main research seed), P159,
   P571, P1454 (legal form), P463 (umbrella association), P749 (parent
   organisation), social media
   (P2013 Facebook, P2003 Instagram, P2002 X, P2397/P11245 YouTube, P4033
   Mastodon), and Wikipedia sitelink titles.
5. Look for a duplicate item: `python3 <skill>/scripts/dup_check.py <QID>`
   (several QIDs at once for a batch). A `LIKELY DUPLICATE` (another
   theatre-like item with the same name that holds the Wikipedia sitelink the
   row item lacks) → keep writing for the row QID, give the article's
   sitelink from the other item, and propose the merge into the older item in
   the qs-report and the report's "Data conflicts". Don't add a sitelink that
   another item holds. A row item without a duplicate whose Wikipedia article
   exists but isn't linked → `{"term": "sitelink", "site": "dewiki", "v":
   "<title>"}` in the spec.
6. ⛔ P31 is clearly not a theatre group (a person, a place) → stop and ask
   the user.
   ⛔ MCP unavailable or the item can't be read → say so and stop. Never
   fabricate item contents.

Other MCP calls, only if needed: `get_statement_values` for a statement's
qualifiers or references; `search_items` when given a name instead of a QID;
`execute_sparql` for real graph questions only.

## Step 2 — Research

Hand this whole step to one general-purpose subagent with `model: sonnet`.
Give it the Step 1 notes (name, town, P856, P159, P463, sitelink titles, and
anything on the item that looks wrong, e.g. a seat in the big city next door),
the absolute paths (`<skill>`, output folder, `<base>`) and this section; it
returns only the ledger lines, so fetched pages stay out of the main
conversation. Tell it to append each ledger line with `echo … >> ledger.txt`
right after saving that source: a subagent that keeps the ledger in its head
loses it when it is cut off, and the next run has to re-read every saved text.
While it researches, the main conversation can start Step 1 of the next group.

Prompt for the subagent (fill in the `<…>`):

```text
You are doing Step 2 (Research) of the amateur-theatre-article skill. Read
<skill>/SKILL.md, sections "Working rules", "Ledger" and "Step 2 — Research",
and follow them. Research inline; don't spawn agents. Today is <date>.
Group: <name> (<QID>), <town>, <state>. Website <P856>. Item notes: <P159, P463,
aliases, sitelinks, anything that looks wrong>.
<base> = <base>; output folder = <folder>. Save each source with
  python3 <skill>/scripts/save_source.py <url> <folder>/sources/<base>/<id>.txt
The <id> is the SRC id: the same string in the file name and the ledger line.
Append each ledger line to <folder>/sources/<base>/ledger.txt with echo >>
right after saving that source.
Return only the ledger lines, plus at most 2 lines of feedback on these
instructions if something was unclear or wasteful.
``` No subagent tool available → do this step inline. Before
starting, look for `sources/<base>/ledger.txt` and `index.tsv`: if an earlier
run left them, give them to the subagent, which continues from there.

Find every item in the checklist, or confirm it can't be found. Log each find
in the ledger with its URL, title and site.

**Save the text of every source** you log, right after reading it:
`python3 <skill>/scripts/save_source.py <url> <output folder>/sources/<base>/<id>.txt`
(Wikipedia: the article URL). Step 5 copies its quotes from these files, so a
fact counts as verifiable only if its words are in the saved text. Failure
(script-rendered page, paywall, block, print only, a 404 for a URL seen only in
search results) → note `no text: <reason>` on the `SRC` line; don't retry. An
expired certificate is handled by the script (it retries over http and names
the URL to cite). A saved page that is mostly navigation: mark it `text (thin)`.

| Find | Details |
|---|---|
| History | founding (both the group's start and the e. V. founding or registration, if different), milestones, renamings, breaks |
| Kind of theatre | language/dialect (Low German, Bavarian …), genre (comedy, open-air, improv, puppetry, youth, senior) |
| Repertoire | **every** production: year, title, author. Not a selection |
| Venue | named playing space |
| Organisation | legal form (e. V., or a section of a larger club), registered address, register entry (`VR 1234`, register court), umbrella associations, parent organisation: for Wikidata (Step 5), shown by the infobox. Festivals, cooperations, other activities: for the article. Not website operators, imprint names or board members |
| Names | former names with the year of each renaming, abbreviations the group itself uses |
| Members | **every dated** member count with its year; split counts (adults + youth). The number of founders or founding members ("12 Gründungsmitglieder") is a member count dated to the founding |
| Status | any statement that the group has ended: register notice (Löschung, Auflösung), press, association list, or the group's own words: a farewell or closing message on its website or social media (*Wir verabschieden uns*, *Der letzte Vorhang ist gefallen*, *Der Verein wurde aufgelöst*, *stellt den Spielbetrieb ein*). Save that page and note the date it gives, or the date of the post |
| Awards | exact name, year, awarding body, production, category/rank. Nominations are not awards |
| Websites, social media | every official site; profile links from the site's footer or header. A platform without a linked profile (also for professional companies): one search `"<name>" <town> <platform>` (Instagram, Facebook, YouTube); a profile it finds counts if it matches name and place (`references/wikidata.md`, "Social media"), logged with `(search: …)` |

Order, with each batch sent in parallel:

1. **Seeds**: official homepage (each saved HTML page ends with a "links on
   this page" section: take subpage URLs and social profile links from it,
   don't guess them; on a list page whose titles are links, the titles are
   there in page order; P856 dead or not resolving: search for the
   group's current site first, often the same name on another domain such as
   `.de` instead of `.com`; a frameset page has no text: save its frame pages,
   e.g. `home.html`), regional directories that link it (Saxony-Anhalt: the
   group's THEATRIS profile on theatris-lsa.de and the LanZe touring catalogue
   theatergastspiele-lsa.de give site, social links, address and scope) plus its subpages `Chronik`, `Archiv`,
   `Rückblick`, `Bisherige Stücke`, `Unsere Stücke`, `Aufführungen`,
   `Spieler`/`Ensemble`/biography pages (for one-person and family companies
   they often hold the founding year),
   `Historie`, `Über uns`, `Verein`, `Impressum` (whichever exist), and each
   Wikipedia sitelink article.
2. **Searches**: `"<name>"`, `"<name>" Theater <town>`, `"<name>" gegründet`,
   `"<name>" Premiere`, `"<name>" Preis OR Auszeichnung`, `"<name>"
   Mitglieder`, `"<name>" Jubiläum`. Then follow promising results: local and
   regional press (reviews, anniversary reports), city or regional wikis,
   municipal culture pages, umbrella-association member pages (fetch the
   association's member list or the group's page on it directly, e.g.
   `vhat.info/<town>`, rather than searching for the membership), festival
   programmes, awarding bodies' winners lists, Festschrift PDFs.
3. **Wayback Machine**: use it only when the website no longer works, or
   when the live site has no archive of past productions. Then list
   snapshots with the CDX API instead of the Wayback calendar:
   `https://web.archive.org/cdx/search/cdx?url=<domain>/*&output=json&fl=timestamp,original&filter=statuscode:200&collapse=urlkey&limit=200`,
   and fetch at most 2 snapshots of history or production pages
   (`https://web.archive.org/web/<timestamp>/<original>`). CDX unreachable →
   `https://web.archive.org/web/<year>/<url>` redirects to the nearest
   snapshot; cite the timestamped URL it lands on. Fill remaining
   repertoire gaps from Wikipedia, press, association and festival pages, and
   social media.

**Scope stop**: when the seeds and two independent sources show that the
item isn't a theatre group at all (a professional theatre company *is* a
theatre group: research it fully) (a socio-cultural centre, a one-person
teaching practice, a venue), skip the repertoire and member searches. Collect
only what identifies it: full name and former names, legal form and register,
founding, seat, activities (the theatre part in detail), website status,
social media. Log `PROBLEM scope` and stop.

Scale the depth to the group: a long-running stage with press coverage gets
many more follow-ups than a village group with only a homepage. **Stop
condition**: a checklist item is done when it is found, or when its likely
sources (own site and archive, Wikipedia, targeted searches) have been tried
and the last two searches for it turned up nothing new. Log what's missing as
`PROBLEM weak`.

Source rules:
- The group's own site and social media are primary sources. Use them for
  plain facts (dates, venue, repertoire), never for evaluative claims.
- Add an independent source for a fact even when it is already cited to the
  group's own site.
- Cite press coverage even when the article itself can't be read (paywall,
  blocked, print only): cite it with the title, paper and date you know, for
  the facts visible in the search result, the teaser or a citing page. Log it
  as `PROBLEM unread` so the report flags it.
- A dead website or a gap in productions is not evidence of dissolution; a
  statement that the group has ended is, wherever it appears (`P576`, Step 5).
- A PDF in several columns (event calendars, club magazines) is saved with
  neighbouring columns interleaved: use a date or title from it only when they
  sit together on one line, and quote only single-column runs of text.
- Log contradictions, failed pages and own-site-only claims as `PROBLEM` lines.

**No source besides the Wikidata item** → write a Wikidata-only stub (see
`references/article-format.md`). Log the searches you ran as `PROBLEM lead`.

## Step 3 — Write the article

Read `references/article-format.md`, then write `<base>.wiki` from the ledger:

1. Head: `{{AIGenerated}}`, then `{{Stub}}` (only for a Wikidata-only stub),
   then `{{DynamicInfobox|qid=<input QID>}}`.
2. English prose and headings; proper names in their native form. Neutral,
   third person, no promotional wording.
3. Sections: lead, History, Repertoire (table if there are about five or more
   dated productions), Venue, Organisation, Awards, References. Leave out a
   section you can't source. Legal form, address, umbrella associations and
   parent organisation go to Wikidata (Step 5) for the infobox, not into the
   prose; Organisation only holds what the infobox can't show (see the format
   reference).
4. Links: generic topics → `[[wikipedia:Title|text]]`, amateur-theatre topics
   → local `[[Title]]`. Check all `wikipedia:` targets in **one** call:
   `python3 <skill>/scripts/wp_check.py links "Title 1" "Title 2" …` (prints
   OK / REDIRECT / DISAMBIG / MISSING per title); drop or replace any that are
   missing or disambiguations. A venue, partner or parent that is itself a row in
   `theaterlist.csv` (e.g. a Theaterhaus that also hosts the group) gets a local
   link with that row's label, and its QID is the value for `P115`/`P749`/`P463`.
5. Refs: basic format, all definitions in the `<references>` block, Wikipedia
   cited by `oldid`: `python3 <skill>/scripts/wp_check.py revids de "Title" …`
   prints the permalinks.

## Step 4 — Self-check and feedback report

Check the article; fix any failing point before you go on:

- [ ] Template order and the **input** QID in the infobox; `{{Stub}}` if and only if Wikidata is the only source.
- [ ] Lead bolds the native name and says what and where the group is.
- [ ] Every non-obvious claim is referenced (claims taken only from Wikidata stay unreferenced); no ref repeated sentence after sentence.
- [ ] Every body ref is `<ref name="x" />`, and each name is defined exactly once inside `<references>…</references>`. No purely numeric names (`"2016"`, `"50"`); use e.g. `"season2016"`. No `{{cite …}}` templates.
- [ ] No ref cites Wikidata (no `wikidata.org` URL in any ref). Wikipedia refs use `oldid` permalinks; non-Wikimedia wikis use plain URLs.
- [ ] Every `wikipedia:` target was confirmed by the API; each term is linked once; no `{{Wikipedia article}}`, no External links section, no categories.
- [ ] Every award from the ledger is in Awards with name, year, body and ref.
- [ ] The repertoire table holds every production from the ledger, and its caption says complete or incomplete. No sentence about missing years or productions not found.
- [ ] Organisation has no legal form, address, umbrella association or parent organisation that has a Wikidata item, and no website operators, imprint names or board members. Dropped if nothing else remains.

Then read `references/report-format.md` and write `<base>.report.md` from the
`PROBLEM` lines.

## Step 5 — Wikidata statements (wikibase-ingest)

Read `references/wikidata.md`, and wikibase-ingest `reference/ingest-file.md`
once per session. Work only from the article, the ledger, the saved source
texts and the Step 1 `get_statements` result; no new research, except:
- no social-media links in the ledger → fetch the homepage once for its profile links,
  then one search per platform still missing (rules in `references/wikidata.md`);
- an award without an item → read `references/award-items.md` and follow it.

1. List the facts for the item (property table in the reference file): missing
   ones, and existing ones that lack a real reference.
2. For each, take the article's ref for that fact as the claim's source, and
   copy the passage from the saved text (`grep -n`) as its `quote`.
3. Write `<base>.spec.json`, the compact form described in
   `<skill>/scripts/build_ingest.py`, and expand it with
   `python3 <skill>/scripts/build_ingest.py <base>.spec.json` into
   `<base>.ingest.json` (snaks, `properties`, ASCII ids and claim ids are
   derived). Fix a claim in the spec and rebuild; never hand-edit the ingest
   file before `verify --write`. With `--run` it also runs step 4 (verify, verify
   --write, triage, check) and lists each claim's route. Aliases, ranks and corrections of clear errors (`switch_value`,
   deprecation, wrong descriptions) are claims in it too ("Edits of what the
   item has"). Never remove statements.
4. Run `wi verify` (fix the quotes it can't find), then `verify --write`,
   `triage --policy <skill>/references/policy.json --write` and `check`
   until it reports 0 errors (commands in the reference file).
5. Write `<base>.qs-report.md`. Write no batches, batch URLs, `## Batches`
   section or `000_*` files.

⛔ No shell, or the `wi` tools can't run (no network, no `uv`, PyPI blocked) →
still write the ingest file, say that it is unchecked, and give the user the
step 4 commands.

## Step 6 — Hand over

In the final message:
1. Name the files written.
2. Say how the claims were routed (`wi check`/`triage` counts: direct,
   curator) and which passages failed the check.
3. Tell the user to run `archive_refs.py` and then `build_batches.py` on the
   output folder next. The first adds archive links to the refs and to the
   ingest files' sources; the second merges the ingest files into
   `000_all.ingest.json` and runs `preflight` and `next` (batches in
   `batches/`). Run it as `uv run build_batches.py` in this repository, so it
   uses the wikibase-ingest it depends on. The batches are only ready after
   that. Upload order: the direct batches, then the curator batches after
   reading their review sheets (`batches/curator_NNN.md`). After
   each upload: `wi resolve 000_all.ingest.json <report.csv>`, which writes the
   claims that waited for new award items. By default `build_batches.py` also
   puts the curator's added statements into `como/claims_curator.json`, a Yes/No
   Como game the user uploads unlisted and plays alone (`--no-curator-game` turns
   this off); `wi como-sync 000_all.ingest.json <game URL>` and a rerun put the
   confirmed ones into the next direct batch. Edits, descriptions, aliases, P159
   switches, award items and claims naming them stay on the sheets.
4. List facts outside the default property set (e.g. P973) and ask
   whether to add them to the default set.

Then stop.

## Follow-up: "<award label> is Q…"

Read `references/award-items.md`, section "Resolving", and follow it for the
whole output folder. No new research.
