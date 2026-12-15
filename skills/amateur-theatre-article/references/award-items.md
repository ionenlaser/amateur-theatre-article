# Awards without a Wikidata item

Read this only when an award has no item, or when the user reports a created award QID.

A new award item is a source entity of the ingest file with `status: create`.
wikibase-ingest writes its `CREATE` block into a curator batch, and the group's
`P166` claim waits until the item exists: `resolve` fills in the new QID from
the QuickStatements report. No placeholders, no extra files.

## 1. Decide: propose an item?

All three must hold:

- a **fixed official name** (`Bayerischer Amateurtheaterpreis`, `Kulturpreis der Stadt Achim`);
- an **identifiable awarding body** (association, municipality, foundation, festival);
- **evidence about the award itself** (winners list, statute or call for entries, the
  body's page, press naming the prize); ideally recurring.

Fails (→ report under "Not concrete enough", with the reason): certificates of
thanks, unnamed mentions, newspaper polls with no other trace, "Sonderapplaus",
festival invitations, nominations.

## 2. Check for duplicates

Stop at the first hit:

1. `search_items` on the native name, the English name and variants (with or
   without year, body name, legal form).
2. If the awarding body has an item: SPARQL for items with `P1027` = that body.
3. Output folder: a `*.ingest.json` that already has the entity
   `_:award:<slug>` (`grep -l '"_:award:<slug>"' *.ingest.json`) → reuse it (step 5).

A hit in 1 or 2 → use that item for `P166` (a normal claim).

## 3. Research the award

The only new research allowed in Step 5. A few searches: `"<award>" verliehen`,
`Preisträger`, `Satzung`, `Ausschreibung`. Main reference: the awarding body's
page; save its text like any other source
(`sources/<base>/award-<slug>.txt`).

## 4. Add the award to the ingest file

`<slug>` = the German label, lowercased, spaces and punctuation as `-`
(`kulturpreis-der-stadt-achim`). The award's source id is `src:award:<slug>`
(not tied to the group, because other groups' files copy it).

The entity:

```json
"_:award:beispieler-amateurtheaterpreis": {
  "kind": "award", "status": "create",
  "route": "curator",
  "route_reason": "No item: search_items (de, en, variants) and SPARQL on P1027 = Q… found none. Named prize with statute and winners list.",
  "labels": {"de": "Beispieler Amateurtheaterpreis", "en": "Beispieler Amateurtheaterpreis"},
  "descriptions": {"de": "Preis für Amateurtheater im Landkreis Beispiel",
                   "en": "amateur theatre award in the district of Beispiel, Germany"},
  "aliases": {"de": ["Beispieler Theaterpreis"]},
  "source": "src:award:beispieler-amateurtheaterpreis",
  "url": "https://landkreis-beispiel.de/amateurtheaterpreis"
}
```

`labels.en` is the same as German unless an official English name exists.
Labels and descriptions: no double quotes, label ≠ description.

Its creation claims, each with `"only_if_created": true`, `"route": "curator"`,
`"route_reason": "Creation statement of a proposed award item; reviewed with the item."`,
`"hint"` naming the page the fact comes from, and a quote where the text states it.
Ids `award:<slug>:<PID>`. Add only statements the sources support. Resolve every
item value with `search_items` and confirm with `get_statements`; never guess QIDs or PIDs.

| Statement | Property | Notes |
|---|---|---|
| Instance of | `P31` | required. Most specific existing class: theatre award, culture prize, award |
| Conferred by | `P1027` | skip if the body has no item (never create one) |
| Country | `P17` | |
| Jurisdiction | `P1001` | state, district or municipality covered |
| Official name | `P1448` | monolingual, `de` |
| Inception | `P571` | year founded or first awarded |
| Abolished | `P576` | only with explicit evidence |
| Part of | `P361` | festival or competition, if it has an item |
| Named after | `P138` | only if the namesake has an item |
| Prize money | `P2121` | quantity with the euro as unit + `P585` |
| Interval | `P2257` | `1` / `2` with the year as unit: annual, biennial |
| Website | `P856` | the award's own page, with `P407` language of work (usually `Q188` German) |

At least two of them (`min_statements`), `P31` among them. Reference every
statement except the website to `src:award:<slug>`. Never create items for
awarding bodies or people.

The group's claim points to the entity: `"property": "P166", "value":
"_:award:<slug>"`, with `P585` (and `P1686`), referenced to the winners list or
press source. No `P1027` qualifier: the awarding body is on the new item.

## 5. An award another group's file already proposes

Copy into this group's ingest file, **unchanged**: the entity, its creation
claims (same ids) and the `src:award:<slug>` source. `build_batches.py` merges
the files; identical definitions merge into one item, different ones are an
error. Then add this group's own `P166` claim.

List the award in the report under "New items proposed".

## Resolving: "<award label> is Q…"

Usually nothing to do: the user uploads the curator batch with the `CREATE`
block and runs `wi resolve 000_all.ingest.json <report.csv>`, which stores the
QID and writes the waiting `P166` lines into the next batch.

If the user created the item some other way and tells you "<award label> is
Q…":

1. `get_statements` on the QID: label = the entity's German label, `P31` and
   `P1027` match its creation claims. ⛔ Mismatch → stop and ask. Given only a
   label → `search_items`.
2. In the output folder:
   `wi decide 000_all.ingest.json _:award:<slug>=Q… --reason "created by hand"`, then
   `wi next 000_all.ingest.json`. The creation claims are dropped (the item
   exists), the `P166` claims go into the next batch. Tell the user not to
   upload the curator batch that still holds the award's `CREATE` block
   (`grep -l '<German label>' batches/curator_*.qs`): delete that block from it.
3. In each affected `<base>.qs-report.md`: delete the award from "New items
   proposed" (and the `### New items proposed` heading if it's empty).
