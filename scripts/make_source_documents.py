"""Render the synthetic incident rows into messy 'public records response' documents.

WHY
---
The workshop demonstrates the Cradle-2-Prison (C2P) pipeline in miniature: public
records arrive as whatever the originating department happened to keep on file,
and the work is turning that into structured, auditable data.

Starting the demo from a clean CSV would skip the entire problem. So this script
takes the synthetic rows from `sample_school_incidents.csv` and lays them out as
six source documents that reproduce, at small scale, every situation the real
project ran into:

  1-3. Three departments sharing one records-management template, with a real
       text layer. One parser, written once, handles all three --- the payoff
       that makes deterministic extraction worth it.
  4.   A fourth department on a completely different template. The first parser
       does not touch it; a second one is needed.
  5.   A scan with no text layer at all. Nothing to parse --- this is the page
       that has to be read as an image.
  6.   A decoy: a filename that promises arrest records, containing a policy
       memo with no incident data. In the real project, filenames proved
       unreliable in both directions, so content decides, never the name.

One of the three text-layer documents also carries incomplete redaction by the
originating department --- student names left in the narrative column. That is
not an accident in this script; it is the situation that should stop a pipeline
and require a human decision, and the demo needs it present to show that.

EVERYTHING HERE IS SYNTHETIC. The rows come from `make_sample_data.py`, which
generates them from hand-written templates; the names below are invented. No
real record, person, officer, or municipality appears in any of these files.

Run:  python3 make_source_documents.py
Out:  ../source_documents/*.pdf
"""

import csv
import os
import random
import textwrap

from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

SEED = 20261202
HERE = os.path.dirname(os.path.abspath(__file__))
ROWS_CSV = os.path.join(HERE, "sample_school_incidents.csv")
OUT_DIR = os.path.join(os.path.dirname(HERE), "source_documents")

# Invented student names, used ONLY in the deliberately under-redacted file.
#
# Two forms on purpose. The "K. Nowak" form is what a first-pass redaction
# regex is written against, because it is the form you notice first. The other
# forms --- a bare surname in parentheses, a full first-and-last name, a parent
# referred to by title --- are the ones a first pass misses. In the real
# project a first redaction pass over one 600-row file left more than thirty
# names in place, all of them in free-text columns, which is why a full re-read
# became a required last step rather than an optional check.
FAKE_NAMES = [
    "T. Ellery", "M. Vandenberg", "J. Okonkwo-Price", "R. Salgado",
    "D. Whitcomb", "A. Ferreira", "K. Nowak", "B. Adeyemi",
]
FAKE_FULL_NAMES = [
    "Marcus Vandenberg", "Danielle Whitcomb", "Rosa Salgado", "Aiden Ferreira",
]
FAKE_SURNAMES = ["Nowak", "Adeyemi", "Ellery", "Okonkwo-Price"]

# Officers appear in every arrest log, not just the under-redacted one. The
# real project's redaction policy removed name, home address, date of birth,
# Social Security number and phone number for every individual, with officers
# acting in an official capacity the sole exception --- so these must survive
# redaction, and a sweep that strips them is wrong in the other direction.
OFFICERS = [
    "Sgt. Alvarez", "Ofc. Brennan", "Det. Mwangi", "Ofc. Kowalczyk",
    "Sgt. Dufresne", "Ofc. Haverford",
]

LEFT = 54
TOP = 720


def load_rows():
    with open(ROWS_CSV, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def new_page(c, title, subtitle):
    c.setFont("Helvetica-Bold", 13)
    c.drawString(LEFT, TOP + 36, title)
    c.setFont("Helvetica", 8.5)
    c.drawString(LEFT, TOP + 22, subtitle)
    c.line(LEFT, TOP + 14, 558, TOP + 14)


# ---------------------------------------------------------------------------
# Template A: "arrest_log" --- per-record blocks under a fixed header line.
# Shared by three departments, which is the whole point.
# ---------------------------------------------------------------------------

def render_arrest_log(path, town, rows, rng, leak_names=False):
    c = canvas.Canvas(path, pagesize=letter)
    y = TOP
    new_page(c, f"{town.upper()} POLICE DEPARTMENT",
             "SCHOOL-RELATED ARREST LOG / RESPONSE TO PUBLIC RECORDS REQUEST")

    for i, row in enumerate(rows):
        if y < 120:
            c.showPage()
            y = TOP
            new_page(c, f"{town.upper()} POLICE DEPARTMENT",
                     "SCHOOL-RELATED ARREST LOG (CONTINUED)")

        ident = f"{row['record_id']}-{rng.randint(1000, 9999)}"
        date = f"{rng.randint(1,12):02d}/{rng.randint(1,28):02d}/{row['school_year'][:4]}"
        time = f"{rng.randint(7,15):02d}:{rng.randint(0,59):02d}"
        addr = f"{rng.randint(10, 890)} {rng.choice(['Main','School','Elm','Center','Pleasant'])} St"

        c.setFont("Courier-Bold", 8.5)
        c.drawString(LEFT, y, f"{ident}  {date}@{time}  {addr}")
        y -= 12

        age = rng.randint(13, 18)
        dob_year = int(row["school_year"][:4]) - age
        dob = f"{rng.randint(1,12):02d}/{rng.randint(1,28):02d}/{dob_year}"

        c.setFont("Courier", 8.5)
        c.drawString(LEFT + 12, y, f"OFFENSE: {row['report_text'].strip()}")
        y -= 11
        c.drawString(LEFT + 12, y,
                     f"AGE: {age}   SEX: {rng.choice('MF')}   DOB: {dob}   "
                     f"DISP: {rng.choice(['ARREST','SUMMONS','REFERRAL','NO ACTION'])}")
        y -= 11

        # Not every record carries a contact number --- real exports are ragged
        # like this, and a parser has to tolerate the field being absent.
        if rng.random() < 0.6:
            c.drawString(LEFT + 12, y,
                         f"CONTACT PH: 617-555-{rng.randint(100, 199):04d}")
            y -= 11

        officer = rng.choice(OFFICERS)
        if leak_names:
            # The originating department's own redaction failed here --- and it
            # failed in several different shapes, which is the hard part.
            form = rng.randint(0, 3)
            if form == 0:
                narrative = (f"Reporting officer {officer} spoke with student "
                             f"{rng.choice(FAKE_NAMES)} regarding the above. "
                             f"Parent/guardian contacted.")
            elif form == 1:
                narrative = (f"{officer} responded. Student "
                             f"{rng.choice(FAKE_FULL_NAMES)} was released to a "
                             f"parent at the scene.")
            elif form == 2:
                narrative = (f"On arrival {officer} separated the parties. The "
                             f"student ({rng.choice(FAKE_SURNAMES)}) declined "
                             f"medical attention.")
            else:
                narrative = (f"{officer} contacted the parent, "
                             f"Mrs. {rng.choice(FAKE_SURNAMES)}, by telephone. "
                             f"No further action at this time.")
        else:
            narrative = (f"Reporting officer {officer} documented the above. "
                         f"Parent/guardian contacted.")

        for line in textwrap.wrap(narrative, 86):
            c.drawString(LEFT + 12, y, line)
            y -= 10

        y -= 8

    c.save()


# ---------------------------------------------------------------------------
# Template B: "dispatch_911_log" --- a columnar call log. Different shape
# entirely, so the Template A parser produces nothing useful on it.
# ---------------------------------------------------------------------------

def render_dispatch_log(path, town, rows, rng):
    c = canvas.Canvas(path, pagesize=letter)
    y = TOP
    new_page(c, f"Town of {town} — Communications Division",
             "CALLS FOR SERVICE, SCHOOL ADDRESSES — EXPORT")

    c.setFont("Helvetica-Bold", 8)
    c.drawString(LEFT, y, "CALL NUM")
    c.drawString(LEFT + 70, y, "DATE")
    c.drawString(LEFT + 135, y, "TIME")
    c.drawString(LEFT + 180, y, "REASON / ACTION TAKEN")
    y -= 13

    for row in rows:
        if y < 90:
            c.showPage()
            y = TOP
            new_page(c, f"Town of {town} — Communications Division",
                     "CALLS FOR SERVICE (CONTINUED)")
            y -= 13

        c.setFont("Helvetica", 8)
        call = f"{row['school_year'][:4]}-{rng.randint(10000,99999)}"
        date = f"{rng.randint(1,12):02d}/{rng.randint(1,28):02d}/{row['school_year'][:4]}"
        time = f"{rng.randint(7,16):02d}{rng.randint(0,59):02d}"
        c.drawString(LEFT, y, call)
        c.drawString(LEFT + 70, y, date)
        c.drawString(LEFT + 135, y, time)

        reason = row["report_text"].strip()
        wrapped = textwrap.wrap(reason, 52) or [""]
        c.drawString(LEFT + 180, y, wrapped[0])
        y -= 10
        for extra in wrapped[1:]:
            c.drawString(LEFT + 180, y, extra)
            y -= 10
        y -= 2

    c.save()


# ---------------------------------------------------------------------------
# Template C: the decoy. Looks like records by its filename; is a policy memo.
# ---------------------------------------------------------------------------

def render_policy_memo(path, town):
    c = canvas.Canvas(path, pagesize=letter)
    new_page(c, f"{town.upper()} PUBLIC SCHOOLS",
             "MEMORANDUM OF UNDERSTANDING — SCHOOL RESOURCE OFFICER PROGRAM")
    y = TOP - 10

    body = [
        "1. PURPOSE",
        "This Memorandum of Understanding establishes the terms under which the "
        f"{town} Police Department assigns a School Resource Officer (SRO) to the "
        f"{town} Public Schools, and defines the respective responsibilities of "
        "the parties.",
        "",
        "2. SCOPE OF DUTIES",
        "The SRO shall not be involved in the enforcement of school disciplinary "
        "regulations that do not constitute violations of law. Routine discipline "
        "remains the responsibility of school administrators.",
        "",
        "3. TRAINING",
        "The assigned officer shall complete training in adolescent development, "
        "de-escalation, and the rights of students with disabilities prior to "
        "assignment, and annually thereafter.",
        "",
        "4. DATA AND REPORTING",
        "The Department shall provide the Superintendent with an annual summary of "
        "incidents occurring on school property. Individual incident records are "
        "maintained by the Department in accordance with its records retention "
        "schedule and are not transmitted under this agreement.",
        "",
        "5. TERM",
        "This agreement shall remain in effect for three (3) academic years from "
        "the date of execution, and may be renewed by written agreement.",
    ]

    for para in body:
        if not para:
            y -= 8
            continue
        bold = para[0].isdigit() and "." in para[:3]
        c.setFont("Helvetica-Bold" if bold else "Helvetica", 9.5)
        for line in textwrap.wrap(para, 92):
            c.drawString(LEFT, y, line)
            y -= 13
        y -= 2

    c.save()


def rasterize(pdf_path, out_path):
    """Flatten a PDF to an image-only PDF: no text layer survives."""
    import pymupdf

    src = pymupdf.open(pdf_path)
    out = pymupdf.open()
    for page in src:
        pix = page.get_pixmap(dpi=150)
        new = out.new_page(width=page.rect.width, height=page.rect.height)
        new.insert_image(new.rect, stream=pix.tobytes("png"))
    out.save(out_path)
    out.close()
    src.close()


def main():
    rng = random.Random(SEED)
    os.makedirs(OUT_DIR, exist_ok=True)
    rows = load_rows()
    rng.shuffle(rows)

    cursor = 0

    def take(n):
        nonlocal cursor
        chunk = rows[cursor:cursor + n]
        cursor += n
        return chunk

    # 1-3. Three departments, one shared template.
    render_arrest_log(os.path.join(OUT_DIR, "Ashfield_Hollow_School_Arrests_2021.pdf"),
                      "Ashfield Hollow", take(14), rng)
    render_arrest_log(os.path.join(OUT_DIR, "NorthBrantley_PD_schoolrelated.pdf"),
                      "North Brantley", take(11), rng)
    # This one carries the department's own failed redaction.
    render_arrest_log(os.path.join(OUT_DIR, "Wexmoor_Records_Response_redacted.pdf"),
                      "Wexmoor", take(9), rng, leak_names=True)

    # 4. A different template entirely.
    render_dispatch_log(os.path.join(OUT_DIR, "Cobbs_Ferry_CFS_export.pdf"),
                        "Cobbs Ferry", take(16), rng)

    # 5. A scan with no text layer.
    tmp = os.path.join(OUT_DIR, "_tmp_scan.pdf")
    render_arrest_log(tmp, "Harrowgate", take(10), rng)
    rasterize(tmp, os.path.join(OUT_DIR, "Harrowgate_SKM_C360i24030811220.pdf"))
    os.remove(tmp)

    # 6. The decoy.
    render_policy_memo(
        os.path.join(OUT_DIR, "South_Pelham_Arrest_Data_Request_2022.pdf"),
        "South Pelham")

    print(f"Wrote {len(os.listdir(OUT_DIR))} documents to {OUT_DIR}")
    for name in sorted(os.listdir(OUT_DIR)):
        print("  ", name)


if __name__ == "__main__":
    main()
