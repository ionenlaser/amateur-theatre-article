Upload qs:

Phoenix Theater Berlin (Q122830086)	Phoenix_Theater_Berlin_e.V..wiki, .report.md, .qs, .qs-report.md
Theater28 (Q122830106)	Theater28.wiki, .report.md, .qs, .qs-report.md
Theaterwerkstatt Kladow (Q122830107)	Theaterwerkstatt_Kladow_e._V..wiki, .report.md, .qs, .qs-report.md

And upload qs of articles3, 4 and 5. 6-> 10 complete
I wrote 17 articles to `articles8/` and set them to `generated=true` in [theaterlist.csv](theaterlist.csv). I stopped after Theater INTERAKTIWo because the session's context was getting full; nothing was committed. Every article has its `.wiki`, `.report.md`, `.qs` and `.qs-report.md`. All refs are defined and all `wikipedia:` links were checked against the API.

**List updates**
- I also set the 10 groups from `articles7/` that already had a full set of files to `true`.
- **Left as `false`:** FUGA – das neue theater für berlin. `articles7/` only has a `.wiki` for it (no report, no QuickStatements), so it still needs Steps 4–5.

**Articles written:** TiHo Theater, Young Boulevard, Die Zeitlosen, Kabarett Korsett, MAGMA Theater Spandau, MusicalClub Berlin, Peter's Friends, Privat-Theater-Gesellschaft Elektra 1911, Schröder Reisen Comedy Bus, The Wild Bunch-Theater, Theater aToc, Theater aus der letzten Reihe, Theater der Erfahrungen – Werkstatt der alten Talente, Theater Diamant, Theater Nikolassee, Theater-Verein Gut Freund 1893, Theater INTERAKTIWo.

**Worth a look before uploading**
- **Theater aus der letzten Reihe:** a search result says the club went into liquidation in July 2024 and was deleted from the register on 19 January 2026. The register page (northdata) blocked me, so I didn't add a dissolution date; the ready-made line is in its `.qs-report.md`.
- **Schröder Reisen Comedy Bus:** this is a commercial show with professional comedians, not an amateur group. You may want to decide whether it belongs in the wiki.
- **Theater INTERAKTIWo:** the German Wikipedia says it was founded in 2002, but Wikidata says 2004 with a reference. I didn't change the Wikidata value.
- **Theater der Erfahrungen:** the Wikidata label adds "– Werkstatt der alten Talente", which is the name of one of the theatre's projects, not of the theatre.
- **Kabarett Korsett:** two Wikidata items look like duplicates for the same adult education centre in Tempelhof-Schöneberg (Q128134996 and Q100988000).
- **Headquarters corrections:** three batches change P159 from Berlin to a more precise place: Nikolassee for Theater Nikolassee, and Spandau for MAGMA and Elektra.

**Next steps**
1. Run `archive_refs.py`, then `build_batches.py` on `articles8/`. The batches aren't ready until both have run.
2. Two new award items are proposed. Run each award-items batch, then tell me the QID:
   - "Studentenwerkspreis für soziales Engagement im Hochschulbereich is Q…" (`TiHo_Theater.award-items.qs`)
   - "Der Julius is Q…" (`MAGMA_Theater_Spandau.award-items.qs`)

**Proposals outside the default property set:** none this round. Should these be added?
- **P1001** (area the award covers) on new award items, for example Spandau for "Der Julius".
- **P361** (part of) to link a festival prize to its festival item. This came up for the Förderpreis of the Göppinger Theatertage, which got no item, only a note in the Wild Bunch report.

The next unprocessed row is Bornreiher Laienspeel (Q122834861).