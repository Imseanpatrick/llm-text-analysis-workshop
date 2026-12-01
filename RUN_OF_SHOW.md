# Run of Show

**Wednesday, December 2, 11am–1pm.** Virtual, demonstration format.

Open the demo session, share the Claude window, present from this file.
Prompts to type are in `> blockquotes`. Everything else is a cue.

Need the detail — what to open, from where, on which screen, and what to say?
[RUN_OF_SHOW_FULL.md](RUN_OF_SHOW_FULL.md).

---

## 0:00 — Framing (10 min)

Deck: title, agenda, objectives, the data note.

- The Cradle-to-Prison Pipeline project: 305 candidate documents, 55+ Massachusetts municipalities.
- Today: triage, extract, reconcile, redact. We convert records. We never decide what an incident was.
- **Say the data is synthetic before anything else.** The real records have names, DOBs, SSNs, addresses, juvenile flags.

## 0:10 — The six documents (15 min)

Open each PDF in `source_documents/`. Don't explain yet.

- Three are the same template from different departments.
- One is a different system entirely.
- One is a scan with no text in it.
- One is named like arrest data and isn't.

> Filenames were unreliable in both directions. A file named like a records extract was a blank intake form. A file named `420` was a policy document.

## 0:25 — Triage (15 min)

> Read every PDF in `source_documents/`. For each one, tell me whether it contains individual incident-level records or not, and what specifically you saw that decided it. Don't go by the filename.

Watch for: South Pelham rejected as an MOU, Harrowgate flagged as having no
text. Harrowgate's verdict should be **unknown**, not "no records" — a document
with no text layer hasn't been read yet. Challenge it if it says otherwise.

Then push back:

> What exactly is in the South Pelham document that made you say it has no incident data? Quote it.

Section 4 says the records aren't in it. Read the sentence, let it land.

## 0:40 — Extraction (20 min)

> Before you write the file, show me the parser and walk me through the regex.

> Ashfield Hollow, North Brantley, and Wexmoor look like the same template. Write one parser in `scripts/` that uses pdfplumber to turn that template into a CSV — one row per record, using the column labels the document itself prints. Run it on all three and write the output to `structured_output/`.

- Deterministic. The logic is in the file; anyone can read it and check it.
- One parser, three departments. The real project: **11 format families across 14 towns**, 22 documents, 2,027 rows.
- The columns are the document's own, not a shared schema. Forcing one layout means inferring values that aren't on the page.

Then point it at the other template:

> Now run that same parser on `Cobbs_Ferry_CFS_export.pdf`.

Zero rows. Second parser needed.

## 1:00 — Break (10 min)

## 1:10 — The scan (15 min)

> `Harrowgate_SKM_C360i24030811220.pdf` has no text layer. Extract its records anyway, and tell me what method you used and how confident you are.

- No OCR. The page is being read as an image.
- Not deterministic, and can't be checked by reading code. Starts at `needs_review`, never `verified`.
- Don't call it "transcribed manually." A model did it.

## 1:25 — Reconcile and log (20 min)

> Load every CSV in `structured_output/` into one dataframe. For each source document, compare the number of rows we extracted against the number of record headers in the raw text, so we're checking the parser against the page rather than against itself.

> Write a second version of the dispatch parser that treats every line as one record, run both on Cobbs Ferry, and show me where the stored values differ.

Both return 16 rows. Two are truncated. **Nothing errors. The count is right the whole time.** Pause here.

- A count proves no record was dropped. It says nothing about whether values are right.

> Write a conversion log with one row per source document — format family, extraction method, rows extracted, review status, and a note. Include the two that produced no records.

- A document read and excluded must be distinguishable from one nobody opened.

## 1:45 — Redaction (10 min)

> Apply this policy to every extracted CSV: remove name, home address, date of birth, Social Security number, and phone number for every individual. Officers acting in an official capacity are the only exception. Apply it to all four documents, including the one whose filename says it's already redacted.

> Now re-read every narrative and tell me whether any name-shaped text is still in there. Don't fix it — report it.

One name caught. Eight of Wexmoor's nine still have names. The sweep was written for one name form; the narratives use four.

> A first pass over one 600-row file left more than thirty names in place, all in free-text columns. The full re-read became a required last step.

## 1:55 — The stop and the takeaways (5 min)

Wexmoor is held. Processing stops and a human decides, and the decision gets recorded.

**A redaction policy that depends on the source document having been redacted properly is not a policy.**

Deck, four takeaways:

1. Ask the system to justify quantitative claims, not merely produce them.
2. Treat convenience proposals as proposals when they touch sensitive data.
3. Test deployment assumptions in a genuinely different environment.
4. Audit documentation for accurate attribution of labor.

> None of these required a more capable model. They required a human who held the whole context.

---

## If asked about classifying offenses

This pipeline doesn't. Collapsing `A&B` and `ASSAULT AND BATTERY` is a coding decision — it belongs to a codebook, not a conversion script. An LLM is useful for it, on the distinct strings rather than every row. Good candidate for a future session.

## If a beat stalls

`git checkout .` resets. Or open the equivalent file from the code panel and talk through it.

## If short on time

Cut the Cobbs Ferry second parser and shorten the conversion log to a mention. The triage, the truncation, the two redaction passes and the Wexmoor stop are the spine.
