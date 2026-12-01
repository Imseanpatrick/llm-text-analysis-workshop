# Working Through It Yourself

This is the take-home version of the December 2 demonstration. The session was
a demonstration rather than a hands-on workshop because access to AI tooling
varies by role and affiliation — so this walkthrough is built so that **you can
run every step with Python alone**, no API key and no AI access required, and
then redo the AI-assisted steps yourself if you do have access.

It follows one process end to end: the Cradle-to-Prison Pipeline project's
extraction pipeline, at small scale. Heterogeneous public records in, structured
and auditable data out. Note what it does *not* do — it never decides what an
incident was. That is a coding decision and it belongs to a codebook, not to a
conversion script.

Everything in `solution/` is the finished version of what was written live.

## Setup

```bash
pip install pandas pdfplumber
```

`reportlab` and `pymupdf` are only needed if you want to regenerate the source
documents from scratch.

## What you're working with

Six documents in `../source_documents/`, standing in for a public-records
response. They are **synthetic** — see the note at the end about why that
matters more than it might seem.

| File | Format | Text layer? |
|---|---|---|
| `Ashfield_Hollow_School_Arrests_2021.pdf` | Arrest log | Yes |
| `NorthBrantley_PD_schoolrelated.pdf` | Same arrest log | Yes |
| `Wexmoor_Records_Response_redacted.pdf` | Same arrest log | Yes |
| `Cobbs_Ferry_CFS_export.pdf` | Calls-for-service log | Yes |
| `Harrowgate_SKM_C360i24030811220.pdf` | Arrest log, scanned | **No** |
| `South_Pelham_Arrest_Data_Request_2022.pdf` | SRO memorandum | Yes |

---

## Step 1 — Triage: what is each document actually?

Before writing any parser, find out what you have. Don't trust the filenames.

```bash
cd solution
python3 -c "
import pdfplumber, glob
for f in sorted(glob.glob('../../source_documents/*.pdf')):
    with pdfplumber.open(f) as pdf:
        text = ''.join((p.extract_text() or '') for p in pdf.pages)
    print(f'{len(text):6d} chars  {f.split(\"/\")[-1]}')
"
```

Two things fall out immediately. `Harrowgate` returns **zero characters** — it
is a scan, and there is nothing to parse. And `South_Pelham_Arrest_Data_Request_2022.pdf`
returns plenty of text, but reading it shows a memorandum of understanding
about the School Resource Officer program, with no incident records in it at
all, despite a filename that promises arrest data.

> In the real project this was not a hypothetical. A file named as though it
> held a records extract was a blank intake form; a file named only `420` was a
> policy document. Every document's content was read before it was classified.

**If you have AI tooling available**, this is the first place to use it. Ask it
to read all six and report what each one is and what decided it — then ask it
to quote the specific text behind one of its answers. Asking a system to defend
a claim rather than just make one is the single habit that caught the most in
the real project.

## Step 2 — Parse what can be parsed

```bash
python3 parse_sources.py
```

Output: 50 rows across four CSVs in `structured_output/`.

Read [`parse_sources.py`](solution/parse_sources.py). Three things are worth
your attention.

**One parser, three departments.** `parse_arrest_log` handles Ashfield Hollow,
North Brantley and Wexmoor, because they are all exports of the same
records-management template. That is the payoff that makes deterministic
parsing worth the effort: you write it once per *format family*, not once per
document. The real project ended up with about eleven.

**The columns are the document's own.** `Offense`, `Disposition`,
`Contact_Phone` — the labels that template prints, not a standardized schema
shared across towns. Forcing heterogeneous records into one fixed layout means
inferring values that are not literally on the page, and once that inference is
sitting in a CSV column it is indistinguishable from something that was read.
The real project reversed an earlier standardized master file for exactly this
reason.

**The ragged field.** Some records carry `CONTACT PH:` and some don't. A parser
that assumes a fixed number of lines per record breaks on the first one that
doesn't have it.

## Step 3 — The scan

`Harrowgate_SKM_C360i24030811220.pdf` has no text layer, so steps 1 and 2 have
nothing to work with. There is no OCR here. The page has to be read as an
image.

If you have AI tooling, hand it the file and ask it to extract the records and
state what method it used. If you don't, open the PDF and read it — that is
genuinely what the alternative is, and feeling how long ten records takes is
part of the point.

Either way the resulting rows have a different status from step 2's. A regex
parser's logic can be audited by reading the code. A page that was read —
by a person or a model — cannot be. It gets checked against the source page or
it does not get checked at all.

> Note the wording. Describing this as transcribed "manually" or "by hand" when
> a model did it misrepresents who performed the work, and misleads a reader
> about how much to trust the result.

## Step 4 — Reconcile, and log what happened

```bash
python3 verify_extraction.py
```

This is the step people skip, and it is the step that makes the output
defensible.

**Counting against the page, not against yourself.** The script counts
record-header lines in the raw text and compares that to the rows each parser
produced. Checking a parser's output against the parser's own totals proves
nothing.

**The failure a row count cannot catch.** The script runs two versions of the
dispatch parser on Cobbs Ferry: the continuation-aware one, and the one you
would write first, where every line is a record. Both return 16 rows. Two of
those rows differ:

```
stored:  UNRULY BEHAVIOR. CRISIS CLINICIAN RESPONDED, NO
source:  UNRULY BEHAVIOR. CRISIS CLINICIAN RESPONDED, NO ARREST.
```

The log wraps long entries onto a second line. The naive parser stores the
first half. Nothing errors, nothing is dropped, and the row count is right the
whole time. You would find this only by reading output against the source page
— which is why every row here carries `Review_Status: needs_review` rather than
`verified`, even though the method is deterministic.

**The conversion log.** `structured_output/conversion_log.csv` gets one row per
source document, *including the two that produced no records*. Harrowgate's
note says there is no text layer; South Pelham's says it is an MOU. Six months
later, a document that was read and excluded has to be distinguishable from a
document nobody opened, and only the log does that.

## Step 5 — Redaction, in two passes

```bash
python3 redact.py
```

The policy, taken from the real project: name, home address, date of birth,
Social Security number and phone number removed from every column for every
individual, with officers acting in an official capacity the sole exception.
Applied to every document — including the one whose filename says `redacted`.

**Pass 1** clears the structured fields and sweeps the narrative text with a
pattern for the name form you notice first: an initial, a period, a surname.
Address, DOB and phone are unambiguous, so that half is complete by
construction. The sweep removes exactly one name.

**Pass 2** re-reads every narrative and reports anything name-shaped still in
there. Eight of Wexmoor's nine narratives still have names:

```
Ofc. Brennan contacted the parent, Mrs. Ellery, by telephone.
Det. Mwangi responded. Student Aiden Ferreira was released to a parent.
On arrival Sgt. Dufresne separated the parties. The student (Adeyemi) ...
```

The sweep is not broken. It does exactly what it says. It was written against
one name form and the narratives use four — a full first-and-last name, a bare
surname in parentheses, a parent referred to by title. The officers survive,
correctly, because they are the policy's one exception.

> In the real project a first redaction pass over one 600-row file left more
> than thirty names in place, all of them in free-text columns. That is why a
> full re-read became a required last step rather than an optional check.

**A side effect worth noticing.** The audit in this step is what caught a
parser bug: when a log ran past one page, the department's letterhead reprinted
mid-file, and `parse_arrest_log` — which treats any unrecognized line as
narrative — appended the banner to whichever record was open at the page break.
No row count caught it. A check written for a completely different purpose did.

## Step 6 — Where the pipeline stops

Wexmoor is stamped `hold_redaction_incomplete` and goes no further.

This is not a bug to code around. It is the point at which processing stops and
a human decides what happens next, and that decision gets recorded rather than
assumed. In the real project, two documents from one town described sensitive
cases involving named minors where the department's own redaction had failed;
work paused on both, and the decision to continue was written down.

A redaction policy that depends on the source document having been redacted
properly is not a policy.

---

## What this pipeline does not do

It never classifies an incident. There is no step here that decides `A&B`,
`A&B.` and `ASSAULT AND BATTERY` are the same thing, and that absence is
deliberate: collapsing them is a coding decision that belongs to a codebook and
to the person who has to defend it, not to a script that claims to be a
faithful conversion of the source.

That work is real and it comes next. An LLM is genuinely useful for it — for
proposing a mapping over the distinct strings rather than every row, and
especially for surfacing the cases where the codebook is ambiguous. If you go
there, the thing to hold onto is that a disagreement between a model and a
human coder is usually a disagreement about the codebook rather than an error,
and the accuracy figure matters far less than the list of cases you had to
decide.

## The four takeaways

From the methods paper behind this demonstration:

1. **Ask the system to justify quantitative claims, not merely produce them.**
   Two genuine analysis bugs were caught only because a specific number was
   challenged and the reasoning behind it re-examined.
2. **Treat convenience proposals as proposals, not defaults, when they touch
   sensitive data.** Asked to make a review tool easier to set up, the obvious
   suggestion was to move it to Google Colab — for documents that must not
   leave a local machine.
3. **Test deployment assumptions in a genuinely different environment.** "No
   installation required" was true and false at the same time, depending on
   whose computer it was tested on.
4. **Audit documentation for accurate attribution of labor.** "Transcribed" is
   technically defensible and still misleading about who did the work.

None of these required a more capable model. They required a human who held the
whole context.

## About the synthetic data

Every row and every document here was generated by the scripts in
`../scripts/`. No real record appears anywhere in this folder.

That is not only a legal precaution. The real records contain names, dates of
birth, Social Security numbers, home addresses and juvenile flags, and the
constraint that they cannot be shown publicly is the same constraint that
shapes how the actual pipeline was built — locally, with no cloud processing,
and with a redaction policy that does not depend on anyone else's.

If you want a synthetic corpus of your own that preserves the shape of
sensitive data without exposing any of it,
[`make_sample_data.py`](../scripts/make_sample_data.py) and
[`make_source_documents.py`](../scripts/make_source_documents.py) are both
seeded and readable, and are a reasonable starting point.
