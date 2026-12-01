"""Build the slide deck for 'AI for Text Analysis with Python Using LLMs'.

Uses the DITI generalized deck template (`ditideck.Deck`) so this deck matches
the other modules in the series: 720x405pt, Cambria, red titles, NULab logo,
alt text on every picture, and no text below 18pt.

Run:  python3 build_slides.py
Out:  ../AI_for_Text_Analysis_with_LLMs_Slides.pptx
"""

import os
import sys

BUILD = os.path.expanduser("~/admin-automation/diti_ml_modules/_build")
sys.path.insert(0, BUILD)

from ditideck import Deck  # noqa: E402

LOGO = os.path.join(BUILD, "nulab_logo_cropped.png")
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   "AI_for_Text_Analysis_with_LLMs_Slides.pptx")

d = Deck(LOGO)

d.title_slide(
    "AI for Text Analysis with Python Using LLMs",
    notes="This is a demonstration, not a hands-on session. Say so in the first "
          "minute: attendees' access to AI tooling varies by role and affiliation, "
          "so everything is shown on screen and the materials are shared afterward. "
          "Invite questions at any point.",
)

d.content("Workshop Agenda", [
    "What public records actually look like when they arrive",
    "Triage: deciding what a document is, by its content",
    "Deterministic extraction, and where it runs out",
    "Reconciling what we extracted against the source page",
    "Applying a redaction policy, and the second pass that finds what the first missed",
    "Where the pipeline stops and a human has to decide",
], notes="Two hours with a break around the one-hour mark. One process end to "
         "end, in the order it actually ran on the real project.")

d.content("Workshop Objectives", [
    "Understand where an AI assistant fits in a research pipeline, and where it does not",
    "Distinguish deterministic extraction from judgment-based extraction",
    "Reconcile extracted output against the source document, not against itself",
    "Record what happened to every document, including the ones that yielded nothing",
    "Treat human verification as structural, not optional",
])

d.content("A Note on the Data", [
    "Everything shown today is **synthetic**, generated from hand-written templates",
    "The real records contain names, dates of birth, Social Security numbers, "
    "addresses, and juvenile flags",
    "They cannot be shown publicly — and that constraint is part of the lesson",
    "The synthetic corpus preserves the *shape* of the real data: the same "
    "categories, the same messiness",
], notes="Do not skip this slide. Someone will ask, and it is better answered "
         "up front than from the chat.")

# ---------------------------------------------------------------- the problem
d.divider("The Problem", notes="Shift from logistics to substance.")

d.content("Public Records Were Written for Paper", [
    "A department logging an arrest is under no obligation to produce it in any particular format",
    "Responses arrive as database printouts, scanned paper, Word documents typed "
    "for the occasion, a screenshot of an email",
    "55+ departments, no two formats alike",
    "This heterogeneity is not an administrative detail — it is the research problem",
], notes="This framing comes from the Cradle-to-Prison Pipeline project: 305 "
         "candidate documents, 73 containing real incident data, 36 municipalities.")

d.steps("The Pipeline", [
    [("Triage", "Read every document. Decide what it actually is — never by filename."),
     ("Extract", "A reusable parser where there is machine-readable text; read the page as an image where there is not.")],
    [("Reconcile", "Count against the page, not against the parser. Log every document, including the empty ones."),
     ("Redact", "One policy, applied uniformly. Then read it all again, because the first pass misses things.")],
], notes="Four stages. The demo walks all four in order. Note what is not a "
         "stage: deciding what an incident was. That is coding work and it "
         "belongs to a codebook.")

d.content("Key Terms", [
    "**Text layer** — machine-readable text embedded in a PDF. Present in a "
    "software-generated printout; absent in a scan of paper",
    "**Format family** — a recurring report template produced by one "
    "records-management system. One parser serves every document that matches it",
    "**Deterministic extraction** — the same input always produces the same "
    "output, and the logic can be checked by reading the code",
    "**Review status** — an explicit record of whether a human has verified a "
    "row: needs_review, in_progress, verified",
], size=18)

# ------------------------------------------------------------------ extraction
d.divider("Extraction")

d.two_column(
    "Two Methods, Two Epistemic Statuses",
    left=[
        "Document has a real text layer",
        "A parser is written once per format family and reused",
        "Same input, same output, every time",
        "Can be audited by reading the script",
        "Scales for free across matching documents",
    ],
    right=[
        "Document is a scan — no text to extract",
        "The page is rendered as an image and read directly",
        "A judgment-based process, not a reproducible one",
        "Cannot be checked by reading code; only against the source page",
        "Every row starts at needs_review, never verified",
    ],
    left_head="Deterministic parsing",
    right_head="Reading the page",
    size=18,
    notes="The point is not that one method is good and the other bad. It is "
          "that they carry different warrants, and the pipeline has to record which "
          "produced each row.",
)

d.content("Filenames Are Not Evidence", [
    "A file named like a records extract turned out to be a blank intake form",
    "A file that looked like routine correspondence held real arrest records",
    "A file named only `420` was a policy document",
    "Every document's content was read before it was classified",
], notes="In the demo this is the South Pelham document: named like an arrest-data "
         "response, actually an SRO memorandum of understanding.")

d.content("Use the Document's Own Columns", [
    "Each CSV carries the labels that document prints — `OFFENSE`, `DISP`, `CONTACT PH`",
    "Not a single schema shared across every town",
    "Forcing one layout onto heterogeneous records means inferring values that "
    "are not literally on the page",
    "Once that inference is a column, it is indistinguishable from something "
    "that was read",
], notes="This was a mid-project reversal, not a first instinct. An earlier "
         "standardized master file had to be set aside because its inferred "
         "values could not be traced back to a source page.")

# -------------------------------------------------------------- reconciliation
d.divider("Reconciliation")

d.content("What a Row Count Does Not Prove", [
    "Two parsers on the same log. Both return 16 rows",
    "`stored:  UNRULY BEHAVIOR. CRISIS CLINICIAN RESPONDED, NO`",
    "`source:  UNRULY BEHAVIOR. CRISIS CLINICIAN RESPONDED, NO ARREST.`",
    "The log wraps long entries; the simpler parser keeps the first line only",
    "Nothing errored. Nothing was dropped. The count was right the whole time",
], size=18, notes="Let the two lines sit on screen before explaining them. A count "
                  "check proves no record was dropped and says nothing about whether "
                  "the values are right — which is why every row stays at "
                  "needs_review even though the method is deterministic.")

d.content("The Conversion Log", [
    "One row per source document — format family, method, rows extracted, status, note",
    "Including the documents that produced **no** rows",
    "Harrowgate: no text layer. South Pelham: an MOU, no incident data",
    "A document that was read and excluded has to be distinguishable from a "
    "document nobody opened",
], notes="Six months later this is the only thing that can answer 'did anyone "
         "look at this one?'")

# ------------------------------------------------------------ ethics, takeaways
d.divider("Verification and Ethics")

d.content("The Privacy Protocol", [
    "One redaction policy applied uniformly, regardless of what the source document did",
    "Name, home address, date of birth, SSN, and phone number removed from every "
    "column, for every individual",
    "The sole exception: officers acting in an official capacity",
    "Departments' own redaction sometimes failed — the policy does not depend on theirs",
    "A first redaction pass on one 600-row file missed more than thirty names; a "
    "full re-read is now a required last step",
], size=18, notes="The Wexmoor document in the demo has student names left in the "
                  "narrative. That is the moment processing stops and a human decides.")

d.content("One Pass Is Not Enough", [
    "Structured fields — address, DOB, phone — clear cleanly. That half is done "
    "by construction",
    "The free-text sweep was written against the name form you notice first: "
    "`K. Nowak`",
    "The narratives use four forms. Eight of nine rows still had names after pass one",
    "The sweep is not broken. It does exactly what it says it does",
    "The second read is what finds this — and it also caught a parser bug nothing "
    "else had",
], size=18, notes="The parser bug: a department letterhead reprinting at a page "
                  "break got appended to whichever record was open, because the "
                  "parser treats unrecognized lines as narrative. No row count "
                  "caught it. A check written for a different purpose did.")

d.content("Four Takeaways for Working with AI on Sensitive Data", [
    "**Ask the system to justify quantitative claims**, not merely produce them",
    "**Treat convenience proposals as proposals**, not defaults, when they touch sensitive data",
    "**Test deployment assumptions in a genuinely different environment**",
    "**Audit documentation for accurate attribution of labor**",
], notes="From Section 7 of the methods paper. One example each: two real analysis "
         "bugs were caught only because a specific number was challenged; a cloud "
         "workflow was proposed for documents that must stay local; “no "
         "installation required” was true and false at once depending on whose "
         "machine it was; “transcribed” can misrepresent who did the work. "
         "Close on the line that none of these required a more sophisticated model — "
         "they required a human holding the whole context.")

d.content("What This Pipeline Does Not Do", [
    "It never decides what an incident *was*",
    "Collapsing `A&B` and `ASSAULT AND BATTERY` is a coding decision — it belongs "
    "to a codebook and to the person who defends it",
    "An LLM is genuinely useful for that work, on the distinct strings rather "
    "than every row",
    "The useful output there is not an accuracy figure. It is the list of cases "
    "where the codebook was ambiguous",
], size=18, notes="Someone will ask about classification, so answer it on your own "
                  "terms. This is a good candidate for a future session.")

d.content("Discussion", [
    "What arrives in your own work in a shape nobody designed for analysis?",
    "What would you check an extraction against, if not its own row count?",
    "What would someone need to be told about a document that produced no data?",
    "Where in your workflow should processing be able to stop, and who decides?",
])

d.content("Materials and Further Reading", [
    "[Introduction to Python (DITI)](https://github.com/NULabNortheastern/digitalassignmentshowcase/tree/main/coding_quantitative/generalized-python) — the December 1 pre-workshop",
    "[Machine Learning for Text Analysis and Classification (DITI)](https://github.com/Imseanpatrick/Generalized-ML-Text-Classification) — the scikit-learn approach",
    "[AI for Text Analysis with BERT (DITI)](https://github.com/Imseanpatrick/Generalized-BERT-Text-Classification) — using a pre-trained language model",
    "[*Programming Historian* lessons](https://programminghistorian.org/en/lessons/)",
    "Rogers & Stewart, *A Human-AI Collaboration for Administrative Record "
    "Transformation* (working draft)",
], size=18)

d.thanks("Sean Rogers")

warnings = d.save(OUT)
print("saved:", OUT)
print("warnings:", warnings or "none")
