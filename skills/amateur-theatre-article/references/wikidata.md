# Wikidata statements: the ingest file

The statements go through the **wikibase-ingest** pipeline. You write one ingest
file per group, `<base>.ingest.json`; its tools check every passage against the
saved source text and every statement against the live item, route each claim,
and later write the QuickStatements batches. This file holds only what is
specific to amateur theatre groups: the data model, the IDs, the policy. For the
format itself read wikibase-ingest `reference/ingest-file.md` (the "Top level",
"Sources", "Values" and "Claims" sections; skip the Como parts); its schema is
`wi schema ingest`.

`wi` = `sh <wikibase-ingest skill dir>/scripts/wikibase-ingest`; in the
amateur-theatre-article repository use `uv run --project <repo> wikibase-ingest`
(the pinned, editable version). `<skill>` = this skill's folder.

Write the file through its compact spec: `<base>.spec.json` →
`python3 <skill>/scripts/build_ingest.py <base>.spec.json` (format in the
script's docstring). The skeleton below is what it produces.

Don't write batches, batch URLs, `## Batches` sections or `000_*` files:
`archive_refs.py` adds archive links to the ingest files later, and
`build_batches.py` merges them and runs `preflight` and `next`.

## Inputs

1. The article: a sentence's `<ref>` is its source; the ref definition holds URL and date.
2. The ledger: a fact with a recorded source URL may be used even if it isn't in the article.
3. The saved source texts in `sources/<base>/`: every quote is copied from them.
4. The Step 1 `get_statements` result: what the item already has.

Facts count when the article states them, directly implies them (a name "Vineta
1900" plus a cited 125th anniversary in 2025 → founded 1900; use the implying
sentence's ref), or when the infobox shows them (websites, social media). Legal
form, registered address, umbrella associations and parent organisation are kept
out of the article on purpose: take them from the ledger with its source URL.

A statement already on the item: write the claim anyway if you have a reference
other than Wikipedia and the statement has none (or only `S143`). `verify` finds
the statement (`statement_id`) and the batch line then only adds the reference.
Otherwise skip it.

## Ids

`<key>` = `<base>` in ASCII: ä → ae, ö → oe, ü → ue, ß → ss, other accents
dropped, then every character other than letters, digits and `_ . : -` removed
(`Plattdütsche_Bühn’_Tangstedt` → `Plattduetsche_Buehn_Tangstedt`). The ingest
format accepts nothing else in ids, and only `check` reports it. File and folder
names (`<base>.ingest.json`, `sources/<base>/`) keep `<base>`.

| What | Id |
|---|---|
| ingest file `id` | `<key>` |
| the group | `_:<key>`, `status: match`, `qid` = the input QID, `kind: theatre group` |
| a source | `src:<key>:<ledger id>` (`src:Kellertheater_Hamburg:chronik`) |
| a claim | `<key>:<PID>:<value slug>` (`Kellertheater_Hamburg:P571:1951`, `…:P2124:2019`, `…:P166:kulturpreis-achim-2018`) |
| an award to create | `_:award:<slug of its German label>`, see `award-items.md` |

Ids must be stable: a rerun of the same group gives the same ids.

## File skeleton

```json
{
  "format": "wikibase-ingest", "version": 2,
  "id": "Kellertheater_Hamburg",
  "project": "Amateur Theatre Wiki: Kellertheater Hamburg (Q123456789)",
  "language": "en",
  "sources": {
    "src:Kellertheater_Hamburg:chronik": {
      "label": "Chronik, Kellertheater Hamburg e. V.",
      "url": "https://kellertheater.de/chronik",
      "snaks": [{"property": "P854", "value": {"type": "string", "value": "https://kellertheater.de/chronik"}},
                {"property": "P813", "value": {"type": "time", "time": "+2026-10-14T00:00:00Z", "precision": 11}}],
      "text_path": "sources/Kellertheater_Hamburg/chronik.txt", "markup": "none"
    },
    "src:Kellertheater_Hamburg:dewiki": {
      "label": "German Wikipedia: Kellertheater Hamburg",
      "url": "https://de.wikipedia.org/w/index.php?oldid=245000000",
      "snaks": [{"property": "P143", "value": "Q48183"}],
      "text_path": "sources/Kellertheater_Hamburg/dewiki.txt", "markup": "none"
    }
  },
  "properties": {"P571": {"label": "inception", "datatype": "time"}, "…": {}},
  "source_entities": {
    "_:Kellertheater_Hamburg": {"kind": "theatre group", "status": "match", "qid": "Q123456789",
      "labels": {"de": "Kellertheater Hamburg"}, "route_reason": "The input QID of this article."}
  },
  "claims": [
    {"id": "Kellertheater_Hamburg:P571:1951", "subject": "_:Kellertheater_Hamburg", "property": "P571",
     "value": {"type": "time", "time": "+1951-00-00T00:00:00Z", "precision": 9},
     "reference": {"source": "src:Kellertheater_Hamburg:chronik"},
     "extraction": "prose", "quote": "Gegründet wurde die Theatergruppe im Herbst 1951"}
  ]
}
```

- `properties` lists every property used: claims, qualifiers and reference
  snaks (`P854`, `P813`, `P143`). Labels in English.
- Datatypes: item `wikibase-item`; `P856` `url`; social media `external-id`;
  `P1448`, `P6375` `monolingualtext`; `P2124`, `P2121` `quantity`; dates `time`.
- `text_path` is relative to the ingest file. No text saved for the source →
  leave `text_path` out (see "Routes").

## Sources and references

One source per ref of the article (or ledger `SRC`), with the same URL and
retrieval date:

| Source | `snaks` |
|---|---|
| Web page (also non-Wikimedia wikis) | `P854` the cited URL exactly as in the ref, `P813` its retrieval date (`/11`) |
| Wikipedia / other Wikimedia project | only `P143` the project (German Wikipedia `Q48183`, English `Q328`; resolve others). No URL, no date |

- **One reference per claim.** Two claims with the same subject, property and
  value become two separate statements, so never write a fact twice. When a
  sentence has two refs, pick one: the source whose saved text holds the
  passage; among those an independent source over the group's own site, and
  either over Wikipedia.
- No archive snaks (`P1065`, `P2960`): `archive_refs.py` adds them. Except for a
  page read in the Wayback Machine (dead site): `P854` the original URL, `P813`,
  `P1065` the snapshot URL, `P2960` its date; `archive_refs.py` leaves it alone.
- Websites, social media: no `reference`, no `quote`.

## Quotes

Every claim with a reference gets `quote`: the passage the fact rests on, copied
**character for character** from the saved text file (find it with `grep -n`),
about one sentence, `[…]` for cuts. Never quote from memory, from a fetch
summary or from the article. A copied certainty or vagueness ("rund 80") must
stay in the quote: `verify` checks the circa qualifier against its cue words.
`extraction`: `field` for a labelled field or table cell (imprint, register,
production list), `prose` for running text, `inference` for an implied fact
(the "Vineta 1900" case; put the reasoning in `hint`).

## Default property set

| Fact | Claim | Quote |
|---|---|---|
| Inception | `P571` time; with two dates each gets `P1013` (below) | yes |
| Headquarters town | `P159` item | yes |
| Registered-seat address | `P6375` monolingual, as qualifier on `P159` | yes |
| Official name | `P1448` `{"type": "monolingualtext", "text": "… e. V.", "lang": "de"}` | yes |
| Legal form | `P1454` item, usually `Q9299236` registered association | yes |
| Register entry | `P12012` external-id (the number) + `P10604` register type + `P2378` register court | yes |
| Former official name | `P1448` with `P580`/`P582`; the current name then `"rank": "preferred"` | yes |
| Umbrella association | `P463` item | yes |
| Field of work | `P101` item, the specific form (puppetry, improv, Low German theatre …) | yes |
| Home venue | `P115` item, the group's regular playing space, if it has an item | yes |
| Short name | `P1813` (monolingual), the abbreviation the group uses itself ("gat", "TiK"); also as alias | yes |
| Parent organisation | `P749` item (the club the group is a section of) | yes |
| Member count | `P2124` quantity + `P585`; `P1480` `Q5727902` if vague | yes |
| Dissolved | `P576` time or `somevalue` | yes |
| Award received | `P166` item + `P585`, optional `P1686`, `P14360` | yes |
| Official website | `P856` + `P407` language of work | no |
| Facebook / Instagram / X | `P2013` / `P2003` / `P2002` | no |
| YouTube channel ID / handle | `P2397` / `P11245` | no |
| Mastodon | `P4033` `"user@instance"` | no |
| Alias / former name | `term: alias` claim (below) | no |

Never add person-valued statements (founders, directors, members). A fact whose
only source is Wikidata is skipped.

## Rules per property

- **P571 inception**: one date → plain `P571`. Two dates → both, each with `P1013`:
  `Q132555` de jure (e. V. founding, or the register entry if both are given),
  `Q712144` de facto (first meeting, rehearsal or performance). At most one of each.
  The de jure date is preferred: give its claim `"rank": "preferred"`. If the item has one
  of them without the qualifier, write the claim with `P1013` (it adds the
  qualifier), then the other. Skip renamings, re-foundings, joining or leaving a
  parent club, or older local traditions.
- **P159 / P6375**: the address only if the source calls it the registered seat, not a venue.
  Replace the item's `P159` value when the sources name a more precise place (a
  district or Ortsteil instead of the whole city or municipality, e.g. `Q758481`
  Aubing instead of `Q1726` Munich; the new value lies in the old one), or when the
  old value is wrong and has no reliable reference (Hamburg for a club in
  Norderstedt, cited only to an association's member list). Write two claims: a
  `switch_value` (`"action": "switch_value"`, `old_value` the old QID, `value` the
  new one, a `hint` with the evidence) and the companion: a plain `P159` claim with
  the new value, its reference and quote (and `P6375`, if known). In one batch the
  switch runs first, and the companion only adds the reference.

  The policy lets the switch go **direct** when nothing speaks against it:
  `triage` sends it direct only together with a companion whose passage is
  verified and unhedged, and with no other `P159` value added. Route the
  companion to the curator yourself (with `route_reason`) when it is doubtful
  even though its passage checks out: the source doesn't name the seat (only a
  contact or chair's address, the group's name), the sources disagree on the
  place, or the old value has a reference that names a seat. The switch then
  follows it to the curator. List every change under "Corrections".
- **P1454 legal form**: when a source (imprint, register, official name) shows the
  group's own form. Not for a section of a larger club. e. V. and GbR: "Known QIDs". Other forms (gGmbH,
  foreign associations): `search_items` + `get_statements` first.
- **P12012 register entry**: from an imprint or register notice ("VR 1234,
  Amtsgericht X"). Value: the number only (`"1234"`); qualifiers `P10604`
  `Q2515188` Vereinsregister and `P2378` the register court (search
  "Amtsgericht X", confirm P31 local court). The format constraint allows only the
  suffixes BHV, HB and FL: a number with another suffix (`292 SB`, a former
  court's register) goes to the curator with `route_reason` saying so.
- **P1448 former names**: a documented renaming ("heißt seit 1984 …") → the old
  name as `P1448` with `P580` (founding or first use) and `P582` (renaming year),
  plus a `term: alias` for it; the current `P1448` repeated with `"rank":
  "preferred"` (and a reference, if it lacks one). Not for spelling variants.
- **P101 field of work**: the form of theatre the group is defined by, beyond the
  `Q455695` amateur theatre most items have: from a passage that names it ("Puppenbühne",
  "Improtheater", "plattdeutsche Komödien", "Theaterpädagogik"). Values: "Known QIDs";
  others via `search_items` + `get_statements`. Not for a single production in another genre.
- **P115 home venue**: the named hall, theatre, castle or community centre the
  group regularly plays in (P115 covers performing-arts organisations), only if
  the venue has an item (`search_items` + `get_statements`); a school hall or
  room without an item stays in the article's Venue section. Not a one-off guest venue.
- **P463 / P749**: only an existing item: take it from "Known QIDs" below, otherwise
  `search_items` + `get_statements`; never create one. A member of a regional
  association is usually also in the BDAT through it: add only memberships a
  source names. `P463` for each umbrella or regional
  association the group is a member of; `P749` when the group is a section of a
  larger club. No item → it stays in the article's Organisation section; mention
  it in the report.
- **P2124 members**: one claim per dated count, all years, each with `P585`
  (`/9` year or exact date) as qualifier. Split exact counts → their sum.
  Undated count → `P585` = year of the retrieval date; mention it in the report.
  The number of founders or founding members is a count with `P585` = the
  founding date.
  Vague counts ("about 80", "rund 50", "über 100") → the number plus `P1480`
  `Q5727902`; the vague word stays in the quote. Plain integers
  (`{"type": "quantity", "amount": "117"}`, no unit).
- **P576 dissolved**: set it whenever a source says the group has ended:
  register notice (Löschung, Auflösung, Liquidation), press, association list,
  or the group's own words, such as a farewell or closing message on its
  website or social media ("Wir verabschieden uns", "Der letzte Vorhang ist
  gefallen", "Der Verein wurde aufgelöst", "stellt den Spielbetrieb ein").
  Quote that sentence. Date: the date the passage names; otherwise the
  date of the message or post (year precision if that's all, with the date
  mentioned in the report); `somevalue` if neither is known. A planned end
  ("wird sich zum Jahresende auflösen") counts once that date has passed. A
  pause ("Pause", "vorerst keine Aufführungen", "suchen Nachwuchs") is not
  dissolution. Never from inactivity or missing information (dead website, no
  recent productions); mention suspected inactivity in the report instead. The
  policy sends it to the curator (or the curator game).
- **P166 awards**: one claim per award and year, always with `P585`. Value =
  the specific prize item, found with `search_items` (native and English name) and
  confirmed with `get_statements` (P31 award/prize, matching conferring body).
  `P1686` for work where that item exists; `P14360` only if the category has an
  item. No `P1027` qualifier: the awarding body belongs on the award item. If the
  award item lacks `P1027`, add it there (a claim with the award item as subject,
  a `_:award:<slug>` entity with `status: match`, referenced);
  qualify `P166` with `P1027` only when several bodies confer the same award and
  the item can't tell which one did. **No item → never use a broader item**; read
  `award-items.md`. Nominations (`P1411`) only on request.
- **P856 websites**: every official site not on the item (new domain, festival or
  youth site). Skip URLs that differ only by `http`/`https`, `www.` or a trailing slash.
  Qualify each with `P407` language of work: the language(s) the site is written in,
  usually `Q188` German; one `P407` per language for a multilingual site (e.g. a
  Low German site → `Q25433`; resolve other languages via `search_items`). An existing
  `P856` without `P407` → write the claim with the qualifier (it adds it).
- **Social media**: from real profile links (site footer/header, an opened
  profile; a profile link from the site is quotable from the saved page's
  "links on this page" section: `"x": "field"`, `"q": "<the URL line>"`), or from a search (`"<name>" <town> instagram`) when the profile
  matches the group on both counts, never guessed:
  - **name**: the profile's display name or handle is the group's name, an alias,
    or its obvious short form (`theater99_scvm` for Theater99 of the SCVM);
  - **place**: its bio, address or posts name the group's town, quarter or venue,
    or its posts name a production from the ledger.
  Not a person's, fan's, festival's or venue's account; two accounts of the
  group → the active one (latest posts), and the other in the report. A match on
  only one count → not added; a `PROBLEM weak` line instead. A profile found by
  search gets `"route": "direct"` and `route_reason` "Found by search: <name
  match>; <place match>." on its claim, and a line in the report under "Weak or
  missing sources", so the reviewer can check it.
  - `P2013` Facebook: the username from `facebook.com/<username>`; for `facebook.com/<Name>-<digits>/`, the numeric id.
  - `P2003` Instagram: the handle, lowercase, without `@` or query string.
  - `P2397` YouTube channel ID: only a `/channel/UC…` id.
  - `P11245` YouTube handle: from `youtube.com/@<handle>`, without `@`, query or trailing path, case kept.
  - Add each one found; don't derive one from another.
- **Item values**: use "Known QIDs" below, or reuse the QID shown in
  `get_statements`, otherwise one `search_items`. Never guess.
- **Time precision**: `9` year, `10` month, `11` day. Year unless the source gives
  an exact date (`"+1951-00-00T00:00:00Z"` for a year).

## Known QIDs

Use these directly, without a lookup.

| QID | Item | Used for |
|---|---|---|
| `Q9299236` | registered association (e. V.) | `P1454` |
| `Q33134157` | Gesellschaft bürgerlichen Rechts (GbR) | `P1454` |
| `Q132555` | de jure | `P1013` on `P571` |
| `Q712144` | de facto | `P1013` on `P571` |
| `Q5727902` | circa | `P1480` on vague counts |
| `Q2515188` | Vereinsregister | `P10604` on `P12012` |
| `Q455695` | amateur theatre | `P101` (usually on the item already) |
| `Q588750` | puppetry | `P101` |
| `Q1140700` | improvisational theatre | `P101` |
| `Q120868314` | Low German theatre | `P101` |
| `Q910179` | theatre pedagogy | `P101` |
| `Q2416110` | youth theatre (theatre for children and young people) | `P101` |
| `Q41755623` | incorrect value | `P2241` on deprecated statements |
| `Q1193907` | link rot | `P2241` on a deprecated `P856` whose domain is dead or for sale |
| `Q2306073` | Soziokulturelles Zentrum | `P31` for a socio-cultural centre listed as a theatre troupe (switch, curator) |
| `Q183` | Germany | `P17` |
| `Q188` | German | `P407` on `P856` |
| `Q48183` | German Wikipedia | `P143` |
| `Q328` | English Wikipedia | `P143` |
| `Q618779` | award | `P31` of award items |
| `Q15383322` | cultural prize | `P31` of award items |

Amateur-theatre associations (`P463` member of; `P1027` conferred by on award items):

| QID | Association |
|---|---|
| `Q1004994` | Bund Deutscher Amateurtheater (BDAT) |
| `Q19769225` | Landesverband Amateurtheater Baden-Württemberg |
| `Q2513550` | Verband Bayerischer Amateurtheater |
| `Q122811369` | Verband Berliner Amateurbühnen |
| `Q122829962` | Brandenburgischer Amateurtheaterverband |
| `Q122829963` | Landesverband Bremer Amateurtheater |
| `Q122829964` | Verband Hamburger Amateurtheater |
| `Q122829965` | Verband Hessischer Amateurtheater |
| `Q122829966` | Landesverband Spiel & Theater Mecklenburg-Vorpommern |
| `Q90135929` | Amateurtheaterverband Niedersachsen |
| `Q122829968` | Amateurtheaterverband Nordrhein-Westfalen |
| `Q122829969` | Landesverband Amateurtheater Rheinland-Pfalz |
| `Q122829970` | Verband Saarländischer Amateurtheater |
| `Q122828970` | Landesverband Amateurtheater Sachsen |
| `Q122829971` | Landeszentrum Freies Theater Sachsen-Anhalt |
| `Q122829972` | Landesverband der Amateurtheater Schleswig-Holstein |
| `Q122829973` | Thüringer Theaterverband |

Awards (`P166`):

| QID | Award | Conferred by |
|---|---|---|
| `Q1204590` | Deutscher Amateurtheaterpreis | `Q1004994` BDAT |
| `Q141739904` | Bayerischer Amateurtheaterpreis | `Q2513550` VBAT |

## Routes

`triage` routes each claim from verified evidence and `<skill>/references/policy.json`:

| Route | Claims |
|---|---|
| `direct` | websites, social media, award-item structure (no passage needed); inception, seat, official name, legal form, memberships, member counts, awards with a verified, unhedged passage; aliases; a `P159` switch with a clean companion (above) |
| `curator` | a passage `verify` couldn't find, a circa qualifier without its cue word, a hedged passage (*wohl, vermutlich, soll*), dissolution (`P576`), edits of existing data except aliases and clean `P159` switches, anything outside the policy. They go into a curator batch with a review sheet |
| `skip` | a statement already on the item with everything the claim has (`verify` says so) |

Set a route yourself, with `route_reason`, only for:
- a claim whose source has no saved text (paywall, print only, script-rendered
  page): `route: curator`, the passage you know from a teaser or citing page as
  `hint`, `route_reason` saying why the text is missing;
- award items to create and their creation claims (`award-items.md`);
- a doubtful `P159` companion (see P159 above): `route: curator`, the switch follows;
- a social-media profile found by search (see Social media): `route: direct`,
  `route_reason` naming the name and place match.

## Run the checks

In the output folder, after writing `<base>.ingest.json`:

```bash
wi verify <base>.ingest.json --cues <skill>/references/cues.json
```

For each `passage not found`: open the text file, copy the passage again
exactly, and fix the quote. A fact that isn't in the text at all: take another
source for it, or drop the claim. Then, once:

```bash
wi verify <base>.ingest.json --cues <skill>/references/cues.json --write
wi triage <base>.ingest.json --policy <skill>/references/policy.json --write
wi check  <base>.ingest.json
```

`check` must end with 0 errors; fix each error and run it again (warnings about
entities without a quote are fine). Don't run `preflight` or `next`. A failed
check you can't fix stays in the curator route; note it in the report.

## Edits of what the item has

Aliases, ranks and corrections are claims in the ingest file too (wikibase-ingest
`reference/ingest-file.md`, "Edits"). Their ids: `<key>:<what>:<slug>`
(`…:alias:de:volksspielbuehne-garstedt`, `…:P159:switch-Q1055-Q3928`). Give each a
`route_reason`; `verify` checks that the edit applies, `triage` routes it (aliases
direct, other edits to the curator unless the P159 rule above lets them go direct).

| Case | Claim |
|---|---|
| Alias / former name | `{"term": "alias", "value": {"type": "monolingualtext", "text": "SeTA", "lang": "de"}}` (no `property`) |
| Wrong description (e.g. the wrong town) | `{"term": "description", "value": {… "lang": "de"}}`, one per language |
| De jure inception preferred | the `P571` claim with `"rank": "preferred"` |
| Wrong value, old value has no reliable ref (only `S143`, none, or a source that doesn't state it) | `"action": "switch_value"`, `old_value`, `value`; plus the companion claim with the right value and your reference |
| Wrong property, right value | `"action": "switch_property"`, `new_property` (same data type only) |
| Outdated value that was once right (old website, former name) | the new value as a claim with `"rank": "preferred"`; the old one stays normal |
| Wrong rank | the claim repeated with the right `rank` |
| Website dead or domain for sale | the `P856` claim repeated with `"rank": "deprecated"`, qualifier `P2241` `Q1193907`, quoting the sale/parking page; curator. Not a sign of dissolution |
| Value never correct | the claim repeated with `"rank": "deprecated"` and qualifier `P2241` `Q41755623` (or another reason, via `search_items`) |

A wrong value backed by a reliable reference: don't change it; report it as a
conflict. Never remove anything (`"action": "remove"`, `remove_qualifier`,
`remove_reference`). List every edit under "Corrections" in the report.

## Report (`<base>.qs-report.md`)

For the person who runs the batches. Only what needs a human: corrections to
existing data, conflicts, doubtful or unusual additions, claims you routed to
the curator yourself, and questions. Plain additions are in the ingest file;
don't list them, and don't list what was skipped. Claims `triage` sent to the
curator get their own review sheet from `next`; don't repeat them. **Leave out
empty sections** (no "None."). No batch URLs, no `## Batches` section. A report
with nothing to flag is just the heading line.

```markdown
# QuickStatements report: <Group name> (<QID>)

## Corrections
- P159 headquarters: Q<wrong> → Q<right> (`switch_value`, direct), per the imprint ("Sitz in …"); old references kept, new one added.

## Conflicts between the item and the article
- Item says inception 1948 with a press reference; the Chronik says 1946. Not changed; check by hand.

## Doubtful additions
- P2124 80 (2026): undated count on the Verein page; dated to the retrieval year.
- P571 1950 (curator): cited to a paywalled Kreiszeitung article; passage only from the teaser.

## Awards
### New items proposed
- *Beispieler Amateurtheaterpreis* (`_:award:beispieler-amateurtheaterpreis`, Landkreis Beispiel, since 2005): why it qualifies, sources.
### Not concrete enough
- "Publikumsliebling 2019" (newspaper poll): no statute or winners list.
### No Wikidata item yet
- …

## Proposals outside the default set
- P973 described at URL https://example-zeitung.de/70-jahre-speeldeel: add?

## Open questions
- …
```
