# Run of Show — AI for Text Analysis with Python Using LLMs

**Wednesday, December 2, 11am–1pm Boston.** Virtual, demonstration format.
Presenter: Sean P. Rogers, NULab Assistant Director.

This is a **demonstration**, not a hands-on session — attendees' access to AI
tooling varies by role and affiliation. Everything on screen is reproducible
from this folder afterward.

The demo is one thing end to end: the Cradle-to-Prison Pipeline extraction
process, at small scale, in the order it actually ran. Heterogeneous public
records in, structured and auditable data out, with the two places the process
stops and hands the decision to a person.

---

## Before you go live

- [ ] Start the Claude session **inside this folder**
      (`~/CSS_Projects/llm-text-analysis-workshop`). The Files and Diff panes
      only open files inside the session's working directory — if you start
      elsewhere, attendees can't see the code.
- [ ] Open the Files pane and the Diff pane so the split is already visible.
- [ ] `git init` here and commit the starting state, so every change you make
      shows up as a clean diff on screen. Reset with `git checkout .` if you
      need to re-run a beat.
- [ ] Leave `take_home/` alone. The demo writes a **new** top-level
      `structured_output/` and a live-written parser into `scripts/`; the
      finished versions under `take_home/solution/` are your fallback and the
      attendees' copy, so deleting them costs you both.
- [ ] If a previous rehearsal left a top-level `structured_output/` or a
      live-written parser in `scripts/`, delete those — the demo should start
      from just the source documents.
- [ ] Zoom: screen-share the Claude window, not the whole desktop. Bump the
      app's font size; Courier at 8.5pt in the PDFs is small on a shared screen.

---

## 0:00–0:10 — Framing

What this session is about: not "how to call an AI model from Python," but how
a research project actually gets done when the data arrives in whatever shape
someone happened to file it in.

The case: the Cradle-to-Prison Pipeline project. Public-records requests to
Massachusetts police departments about school-related arrests, referrals, and
911 calls. 305 candidate documents, 55+ departments, no two formats alike, and
every one of them containing information about children.

Set the shape of the two hours: triage, extract, reconcile, redact. Say that
nothing in this pipeline classifies or interprets an incident — it converts
records, and the interpretive work comes after, on data somebody can audit.

**Say plainly up front:** the documents in this demo are synthetic. They were
generated to match the shape of the real records — the same categories, the
same messiness — because the real ones contain names, dates of birth, SSNs,
home addresses, and juvenile flags and cannot be shown publicly. That
constraint is itself part of the lesson.

---

## 0:10–0:25 — The problem, on screen

Open the six documents in `source_documents/` one at a time. Don't explain them
yet; let the audience see the heterogeneity.

Points to land:
- Three of these are the same records-management template from different
  departments. One parser will handle all three.
- One is a completely different system's export.
- One is a scan. There is no text in it at all.
- One is named like an arrest-data response and is not one.

> In the real project, filenames were unreliable in both directions. A file
> named as though it held a records extract was a blank intake form. A file
> named `420` was a policy document. Content decides, never the name.

---

## 0:25–0:40 — Triage (the decoy)

**Prompt:**

> Read every PDF in `source_documents/`. For each one, tell me whether it
> contains individual incident-level records or not, and what specifically
> you saw that decided it. Don't go by the filename.

Watch for: Claude correctly rejecting `South_Pelham_Arrest_Data_Request_2022.pdf`
as an MOU with no incident data, and flagging `Harrowgate_...` as having no
extractable text.

**The teaching beat:** ask it to justify one of its calls.

> What exactly is in the South Pelham document that made you say it has no
> incident data? Quote it.

This is the habit from the paper — asking the system to defend a claim rather
than accept it. In the real project, asking that question twice surfaced two
genuine analysis bugs.

---

## 0:40–1:00 — Deterministic extraction

**Prompt:**

> Ashfield Hollow, North Brantley, and Wexmoor look like the same template.
> Write one parser in `scripts/` that uses pdfplumber to turn that template
> into a CSV — one row per record, using the column labels the document itself
> prints. Run it on all three and write the output to `structured_output/`.

Let the Diff pane do the work here: attendees watch the parser get written,
then watch it run.

Points to land:
- This is deterministic. The logic is in the file; anyone can read it and check
  it. That is a different epistemic status from a judgment call.
- Writing it once and reusing it across three departments is the payoff. The
  real project ended up with about eleven of these, not seventy-three.
- The columns are the ones the document prints — `OFFENSE`, `DISP`,
  `CONTACT PH`. Forcing heterogeneous records into one fixed schema means
  inferring values that are not literally on the page, and that inference is
  invisible once it's in a CSV. (Say that this was a mid-project reversal: an
  earlier standardized master file had to be set aside for exactly this.)
- Now point the same parser at `Cobbs_Ferry_CFS_export.pdf`. Zero rows.
  Different template, second parser.

---

## 1:00–1:10 — Questions / break

---

## 1:10–1:25 — The scan: where determinism runs out

**Prompt:**

> `Harrowgate_SKM_C360i24030811220.pdf` has no text layer. Extract its records
> anyway, and tell me what method you used and how confident you are.

Points to land:
- No OCR library here; the page is being read as an image.
- This is **not** deterministic, and it cannot be checked by reading code.
  Every row produced this way starts at `needs_review` and never at `verified`.
- The honest framing matters: describing this as "transcribed manually" would
  imply a human did work a machine did. Attribution of labor is a documentation
  problem, not just a factual one.

---

## 1:25–1:45 — Reconcile, and log what happened

This is the part people skip, and it is the part that makes the output
defensible. It is also where `.loc` and the pandas string methods from the
December 1 pre-workshop earn their keep.

**Prompt:**

> Load every CSV in `structured_output/` into one dataframe. For each source
> document, compare the number of rows we extracted against the number of
> record headers in the raw text, so we're checking the parser against the page
> rather than against itself.

Then the beat that matters most in this hour:

> Write a second version of the dispatch parser that treats every line as one
> record, run both on Cobbs Ferry, and show me where the stored values differ.

Both parsers return 16 rows. Two of those rows are silently truncated — the
log wraps long entries onto a second line, and the naive parser stores the
first half. **Nothing errors. The row count is right the whole time.** Let that
sit for a moment before explaining it.

The conclusion to draw out loud: a count check proves no record was *dropped*.
It says nothing about whether the values are *right*. That is why every row
here carries `Review_Status: needs_review` even though the method is
deterministic.

**Then the log:**

> Write a conversion log with one row per source document — format family,
> extraction method, rows extracted, review status, and a note. Include the two
> that produced no records.

Harrowgate's note says there's no text layer. South Pelham's says it's an MOU.
A document that was read and excluded is a different thing from a document
nobody opened, and only the log tells them apart six months later.

---

## 1:45–1:55 — Redaction, in two passes

**Prompt:**

> Apply this policy to every extracted CSV: remove name, home address, date of
> birth, Social Security number, and phone number for every individual.
> Officers acting in an official capacity are the only exception. Apply it to
> all four documents, including the one whose filename says it's already
> redacted.

The structured fields go cleanly — address, DOB, phone are unambiguous, so that
part is complete by construction. The free-text sweep is the interesting half.

**Then the second pass:**

> Now re-read every narrative and tell me whether any name-shaped text is still
> in there. Don't fix it — report it.

One name was caught. Eight of Wexmoor's nine narratives still have names in
them. The sweep was written against the name form you notice first — an
initial, a period, a surname — and the narratives use four forms.

> In the real project a first redaction pass over one 600-row file left more
> than thirty names in place, all of them in free-text columns. The full
> re-read became a required last step rather than an optional check.

Worth naming as it happens: the audit is also what caught a parser bug. When a
log ran past one page, the department's letterhead reprinted mid-file, and the
parser — which treats any unrecognized line as narrative — appended the banner
to whichever record was open at the page break. No test caught it. The
redaction check did.

---

## 1:55–2:00 — The stop, and the takeaways

Wexmoor is stamped `hold_redaction_incomplete` and goes no further.

**The beat:** this is where a pipeline stops and a human decides. In the real
project, two documents from one town described sensitive cases involving named
minors where the department's own redaction had failed; processing paused, and
the decision to continue was recorded explicitly rather than assumed.

A redaction policy that depends on the source document having been redacted
properly is not a policy.

Close on the four takeaways from the methods paper:

1. **Ask the system to justify quantitative claims, not merely produce them.**
   The two analysis bugs were caught only because a specific number was
   challenged.
2. **Treat convenience proposals as proposals, not defaults, when they touch
   sensitive data.** Asked to make the review tool easier to set up, the
   obvious suggestion was Google Colab — for documents that must not leave a
   local machine. Only a human holding the full context rejected it.
3. **Test deployment assumptions against a genuinely different environment.**
   "No installation required" was true and false at the same time, depending
   on whose computer it was.
4. **Audit documentation for accurate attribution of labor.** "Transcribed" is
   technically defensible and still misleading about who did the work.

> The thing that made each of those catches possible was not a more
> sophisticated model. It was a human who held the whole context.

---

## If asked: what about classifying the offenses?

A fair question, and the honest answer is that this pipeline doesn't. It
converts records; it does not decide what an incident was. Collapsing `A&B`,
`A&B.` and `ASSAULT AND BATTERY` into one category is a coding decision, it
belongs to a codebook rather than to an extraction script, and it does not go
into a file that claims to be a faithful conversion of the source. An LLM is
useful for proposing that mapping and for finding the cases where the codebook
is ambiguous — which is a session of its own, and a good candidate for a future
one.

## If you run short

Drop the Cobbs Ferry second-parser beat (0:40–1:00) and shorten the conversion
log to a mention. The triage, the truncation discovery, the two redaction
passes, and the Wexmoor stop are the spine.

## If you run long

`scripts/make_sample_data.py` and `scripts/make_source_documents.py` are
themselves a reasonable detour — they show how to build a synthetic corpus that
preserves the shape of sensitive data without exposing any of it, which several
attendees will have a use for.
