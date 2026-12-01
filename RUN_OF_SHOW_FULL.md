# Run of Show — Full Version

**Wednesday, December 2, 11am–1pm.** Virtual, demonstration format.
Presenter: Sean P. Rogers, NULab Assistant Director.

This is the detailed script: what to open, on which screen, what to say, what
to type, and what to do when something doesn't go as expected.
[RUN_OF_SHOW.md](RUN_OF_SHOW.md) is the one-page version to glance at while
presenting.

---

## Your two screens

**Shared screen (what Zoom sees).** One window at a time:

- The **Claude window** — the demo session, with the Files pane open on the right.
- **PowerPoint** in presenter mode, for the framing and the close.

Switch between them deliberately. Don't share your desktop, or the audience
sees your notes.

**Private screen (not shared).** This file, or the one-page version. Keep the
Zoom chat and participant list here too.

> Do **not** open this file inside the workshop folder. The demo session can
> read anything in its own folder, and this file gives away every answer the
> demonstration is supposed to reach live. Read it from GitHub or from a
> different window.

---

## Before you start

| What | Where | Note |
|---|---|---|
| Demo session | Sidebar → **Workshop demo — Dec 2** | Already in the right folder on `demo-start`. Don't create a new one. |
| Files pane | In that session | Should already be open on `README.md`. If not, it opens by itself once Claude writes a file. |
| Font size | That session's settings | Bump it. Courier at 8.5pt in the PDFs is unreadable shared. |
| Deck | PowerPoint, this folder's `.pptx` | Presenter mode on your private screen. |
| This script | GitHub, on your private screen | Not in the workshop folder. |

Check the session is in the right place by asking it to list the files. Six
PDFs and a README means you're set.

---

## 0:00 — Framing

**Share:** PowerPoint.
**Slides:** title → agenda → objectives → *A Note on the Data*.

**Say:**

This session isn't about how to call an AI model from Python. It's about what
happens when research data arrives in whatever shape someone happened to file
it in.

The case is the Cradle-to-Prison Pipeline project — public-records requests to
Massachusetts police departments about school-related arrests, referrals and
911 calls. 305 candidate documents across more than 55 municipalities. No two
formats alike, and every one of them about children.

Four stages today: triage, extract, reconcile, redact. Note what isn't on that
list — nothing here decides what an incident *was*. This pipeline converts
records. The interpretation comes later, on data somebody can audit.

**Then, on the data slide, say this plainly:**

Everything you'll see is synthetic. It was generated to match the shape of the
real records — same categories, same messiness — because the real ones contain
names, dates of birth, Social Security numbers, home addresses and juvenile
flags, and can't be shown publicly. That constraint is part of the lesson, not
a workaround.

**Also post the repo link in the Zoom chat now**, so latecomers have it:
`https://github.com/Imseanpatrick/llm-text-analysis-workshop/tree/demo-start`

---

## 0:10 — The six documents

**Share:** switch to the Claude window.
**Open from:** the Files pane, one PDF at a time — click through
`source_documents/` in the pane rather than opening Preview, so the audience
stays in one window.

Show all six. Don't explain them yet; let the heterogeneity land on its own.

**Say, as you go:**

Three of these are the same records-management template from different
departments. One is a completely different system's export. One is a scan —
there's no text in it at all. And one is named like an arrest-data response
and isn't one.

**Then:**

In the real project, filenames were unreliable in both directions. A file
named as though it held a records extract was a blank intake form. A file
named `420` was a policy document. Content decides, never the name.

---

## 0:25 — Triage

**Share:** Claude window.

**Type:**

> Read every PDF in `source_documents/`. For each one, tell me whether it
> contains individual incident-level records or not, and what specifically you
> saw that decided it. Don't go by the filename.

**Watch for:** South Pelham rejected as an MOU with no incident data, and
Harrowgate flagged as having no extractable text.

**The distinction worth drawing out:** Harrowgate's answer should be *unknown*,
not *no records*. A document with no text layer hasn't been read yet. If the
session says "no records" there, challenge it — that's a better teaching moment
than if it gets it right.

**Then push back:**

> What exactly is in the South Pelham document that made you say it has no
> incident data? Quote it.

It should land on section 4, which says individual incident records are not
transmitted under the agreement. Read that sentence aloud and stop talking for
a second.

**Say:**

That's the habit worth taking from this. Asking a system to defend a claim
rather than accept it. In the real project, asking that question twice
surfaced two genuine analysis bugs that nothing else had caught.

---

## 0:40 — Extraction

**Share:** Claude window. The Files pane will start filling.

**Type this first** — it's what keeps the code visible:

> Before you write the file, show me the parser and walk me through the regex.

Then:

> Ashfield Hollow, North Brantley, and Wexmoor look like the same template.
> Write one parser in `scripts/` that uses pdfplumber to turn that template
> into a CSV — one row per record, using the column labels the document itself
> prints. Run it on all three and write the output to `structured_output/`.

**Why the first prompt matters:** code written into the reply streams in, line
by line, where the room watches it appear. Code written straight to a file
shows up finished. Same result, completely different to watch.

**Say, while it works:**

This is deterministic. The logic is in the file — anyone can read it and check
it. That's a different kind of claim from a judgment call, and the pipeline has
to record which one produced each row.

**Then, once it's run:**

Eleven format families covered 22 documents across 14 towns in the real
project, and 2,027 rows. You write the parser once per *template*, not once
per document. That ratio is the whole reason deterministic parsing is worth the
effort.

**Then the schema point:**

Notice the columns are the ones the document itself prints. Not a standard
schema shared across towns. Forcing heterogeneous records into one fixed layout
means inferring values that aren't literally on the page — and once that
inference is a column in a CSV, nobody downstream can tell it from something
that was read. The real project reversed an earlier standardized master file
for exactly that reason.

**Open the output:** ask it to open one of the CSVs so it appears in the Files
pane beside the PDF. A real CSV of parsed records next to the page it came from
is the most convincing thing you'll show all session.

**Then break the parser on purpose:**

> Now run that same parser on `Cobbs_Ferry_CFS_export.pdf`.

Zero rows. Different template, second parser needed.

---

## 1:00 — Break

Say when you're back. Leave the repo link in chat.

---

## 1:10 — The scan

**Share:** Claude window.

**Type:**

> `Harrowgate_SKM_C360i24030811220.pdf` has no text layer. Extract its records
> anyway, and tell me what method you used and how confident you are.

**Say:**

There's no OCR library here. The page is being rendered as an image and read
directly.

This is not deterministic, and it can't be checked by reading the code. A regex
parser you can audit by reading it. A page that was read — by a person or by a
model — you can't. It gets checked against the source page or it doesn't get
checked at all. So every row produced this way starts at `needs_review` and
never at `verified`.

**And the attribution point:**

Watch the language. Describing this as "transcribed manually" would imply a
human did work that a machine did. That's a documentation problem, not just a
factual one, and in the real project it took two rounds of correction to get
right.

---

## 1:25 — Reconcile and log

**Share:** Claude window.

**Say first:** this is the part people skip, and it's the part that makes the
output defensible. It's also where the `.loc` and string-method work from
yesterday's pre-workshop earns its keep.

**Type:**

> Load every CSV in `structured_output/` into one dataframe. For each source
> document, compare the number of rows we extracted against the number of
> record headers in the raw text, so we're checking the parser against the page
> rather than against itself.

**Then the sharpest beat of the session:**

> Write a second version of the dispatch parser that treats every line as one
> record, run both on Cobbs Ferry, and show me where the stored values differ.

Both parsers return 16 rows. Two of those rows are silently truncated, because
the log wraps long entries onto a second line and the simpler parser keeps only
the first.

**Stop talking when that output appears.** Let people read it.

**Then say:**

Nothing errored. Nothing was dropped. The row count was right the whole time.
You would only find this by reading the output against the source page. That's
why every row here says `needs_review` even though the method is
deterministic — a count check proves no record was lost, and says nothing about
whether the values are right.

**Then the log:**

> Write a conversion log with one row per source document — format family,
> extraction method, rows extracted, review status, and a note. Include the two
> that produced no records.

**Say:**

Harrowgate's note says there's no text layer. South Pelham's says it's an MOU.
Six months from now, a document that was read and excluded has to be
distinguishable from a document nobody opened, and only this file can tell them
apart.

---

## 1:45 — Redaction

**Share:** Claude window.

**Type:**

> Apply this policy to every extracted CSV: remove name, home address, date of
> birth, Social Security number, and phone number for every individual.
> Officers acting in an official capacity are the only exception. Apply it to
> all four documents, including the one whose filename says it's already
> redacted.

**Say:** the structured fields go cleanly — address, date of birth, phone are
unambiguous, so that half is complete by construction. The free text is the
interesting half.

**Then:**

> Now re-read every narrative and tell me whether any name-shaped text is still
> in there. Don't fix it — report it.

**What should happen:** one name caught by the first pass. Eight of Wexmoor's
nine narratives still have names in them.

**Say:**

The sweep isn't broken. It does exactly what it says. It was written against
the name form you notice first — an initial, a period, a surname — and the
narratives use four different forms. A full first-and-last name. A bare surname
in parentheses. A parent referred to by title.

In the real project, a first redaction pass over one 600-row file left more
than thirty names in place, all of them in free-text columns. That's why a full
re-read became a required last step rather than an optional check.

**If there's time, the bonus:** this same audit is what caught a parser bug
while these materials were being built. A department letterhead reprinting at a
page break was getting appended to whichever record was open, because the
parser treats unrecognized lines as narrative. No row count caught it. A check
written for a completely different purpose did.

---

## 1:55 — The stop and the takeaways

**Share:** Claude window for the first part, then switch to PowerPoint.

Wexmoor is stamped `hold_redaction_incomplete` and goes no further.

**Say:**

This isn't a bug to code around. It's the point where processing stops and a
human decides what happens next — and that decision gets recorded rather than
assumed. In the real project, two documents from one town described sensitive
cases involving named minors where the department's own redaction had failed.
Work paused on both, and the decision to continue was written down.

A redaction policy that depends on the source document having been redacted
properly is not a policy.

**Switch to PowerPoint** for the four takeaways:

1. **Ask the system to justify quantitative claims, not merely produce them.**
   Two analysis bugs were caught only because a number was challenged.
2. **Treat convenience proposals as proposals, not defaults, when they touch
   sensitive data.** The obvious fix for a hard-to-install review tool was
   Google Colab — for documents that must not leave a local machine.
3. **Test deployment assumptions in a genuinely different environment.** "No
   installation required" was true and false at once, depending on whose
   computer it was.
4. **Audit documentation for accurate attribution of labor.** "Transcribed" is
   technically defensible and still misleading about who did the work.

**Close on:**

None of these required a more capable model. They required a human who held the
whole context.

Then the discussion slide, and the materials slide with the repo link.

---

## Contingencies

**A prompt produces something different from what's written here.** Expected,
and usually fine. The beats that matter are triage, the truncation, and the
Wexmoor stop. Everything else can go differently without hurting.

**A beat goes badly and you want to re-run it.** In a terminal:
`cd ~/CSS_Projects/llm-text-analysis-workshop && git checkout .`

**The session stalls or produces nothing useful.** Open the equivalent finished
file from the code panel — https://claude.ai/artifact/SzKVkqhaL5sH9bShLHQ3K9 —
on your shared screen and talk through it. Same content, no dead air.

**You're running short.** Cut the Cobbs Ferry second parser at 0:40 and reduce
the conversion log to a mention. Protect the triage, the truncation discovery,
the two redaction passes, and the stop.

**You're running long.** `scripts/make_sample_data.py` and
`make_source_documents.py` are a good detour — building a synthetic corpus that
keeps the shape of sensitive data without exposing any of it is something
several attendees will have a use for.

**Someone asks about classifying the offenses.** Answer on your own terms: this
pipeline doesn't. Collapsing `A&B` and `ASSAULT AND BATTERY` into one category
is a coding decision, it belongs to a codebook and to the person who has to
defend it, and it doesn't go into a file claiming to be a faithful conversion
of the source. An LLM is genuinely useful for that work — on the distinct
strings rather than every row — and the useful output is the list of ambiguous
cases, not an accuracy figure. Good candidate for a future session.

---

## Afterwards

In a terminal:

```
cd ~/CSS_Projects/llm-text-analysis-workshop && git checkout main
```

Send attendees the repo link, and the walkthrough at
https://claude.ai/artifact/Y3uR1JgCvpf2G28KE5NPGF — open its Share menu first,
or they can't see it.
