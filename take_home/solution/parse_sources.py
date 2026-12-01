"""Parsers for the two text-layer format families in `source_documents/`.

This is the finished version of what gets written live during the demo. One
function per format family, following the structure the real C2P pipeline
settled on: a parser is written once per records-management template and reused
across every department whose documents match it.

Each output CSV uses the column labels that document itself prints, rather than
a standardized schema. That was a deliberate decision in the real project:
forcing heterogeneous records into one fixed layout requires inferring values
that are not literally on the page.

Run:  python3 parse_sources.py
Out:  ../structured_output/*.csv
"""

import csv
import os
import re

import pdfplumber

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "..", "source_documents")
OUT = os.path.join(HERE, "..", "structured_output")

# ---------------------------------------------------------------------------
# Format family A: "arrest_log"
#
#   R0168-2550 09/22/2021@13:33 848 School St
#   OFFENSE: A&B
#   AGE: 13 SEX: F DOB: 04/11/2008 DISP: REFERRAL
#   CONTACT PH: 617-555-0148
#   Reporting officer Sgt. Alvarez documented the above. Parent/guardian
#   contacted.
#
# The contact number is present on some records and absent on others, which is
# how real exports come: the parser has to tolerate the field not being there
# rather than assume a fixed number of lines per record.
#
# Shared by Ashfield Hollow, North Brantley, Wexmoor and (as a scan, so not
# parseable here) Harrowgate.
# ---------------------------------------------------------------------------

ARREST_HEADER = re.compile(
    r"^(?P<ident>[A-Z]\d{4}-\d{4})\s+"
    r"(?P<date>\d{2}/\d{2}/\d{4})@(?P<time>\d{2}:\d{2})\s+"
    r"(?P<address>.+)$"
)
ARREST_DEMOG = re.compile(
    r"^AGE:\s*(?P<age>\d+)\s+SEX:\s*(?P<sex>[MF])\s+"
    r"DOB:\s*(?P<dob>\d{2}/\d{2}/\d{4})\s+DISP:\s*(?P<disp>.+)$"
)
ARREST_PHONE = re.compile(r"^CONTACT PH:\s*(?P<phone>.+)$")

# Page furniture. When a log runs past one page, the department title and the
# "(CONTINUED)" banner print again mid-file --- and because this parser treats
# any unrecognized line as narrative text, those banners end up appended to
# whichever record happened to be open at the page break.
#
# That bug was not caught by reading the parser or by checking row counts. It
# was caught by the redaction audit in `redact.py`, which flagged capitalized
# text in a narrative column that should not have contained any.
PAGE_FURNITURE = re.compile(r"POLICE DEPARTMENT|ARREST LOG|RECORDS REQUEST")

ARREST_FIELDS = ["Record_ID", "Date", "Time", "Address", "Offense",
                 "Age", "Sex", "DOB", "Disposition", "Contact_Phone",
                 "Narrative"]


def parse_arrest_log(pdf_path):
    """Return a list of record dicts from one arrest-log PDF."""
    with pdfplumber.open(pdf_path) as pdf:
        lines = []
        for page in pdf.pages:
            lines.extend((page.extract_text() or "").split("\n"))

    records = []
    current = None

    for raw in lines:
        line = raw.strip()
        if not line:
            continue

        header = ARREST_HEADER.match(line)
        if header:
            if current:
                records.append(current)
            current = {f: "" for f in ARREST_FIELDS}
            current["Record_ID"] = header["ident"]
            current["Date"] = header["date"]
            current["Time"] = header["time"]
            current["Address"] = header["address"].strip()
            continue

        if PAGE_FURNITURE.search(line):
            continue

        if current is None:
            continue  # title lines above the first record

        if line.startswith("OFFENSE:"):
            current["Offense"] = line[len("OFFENSE:"):].strip()
            continue

        demog = ARREST_DEMOG.match(line)
        if demog:
            current["Age"] = demog["age"]
            current["Sex"] = demog["sex"]
            current["DOB"] = demog["dob"]
            current["Disposition"] = demog["disp"].strip()
            continue

        phone = ARREST_PHONE.match(line)
        if phone:
            current["Contact_Phone"] = phone["phone"].strip()
            continue

        # Anything else belongs to the narrative, which wraps across lines.
        current["Narrative"] = (current["Narrative"] + " " + line).strip()

    if current:
        records.append(current)
    return records


# ---------------------------------------------------------------------------
# Format family B: "dispatch_911_log"
#
#   CALL NUM   DATE        TIME  REASON / ACTION TAKEN
#   2022-30307 10/16/2022  0723  ALARM, ACCIDENTAL. BUILDING CHECKED, ALL SECURE.
#
# Long reasons wrap onto the following line. A parser that treats every line as
# one record silently truncates those entries -- the second half of the text
# just disappears, and nothing errors. The continuation handling below is the
# whole reason this parser is more than three lines long.
# ---------------------------------------------------------------------------

DISPATCH_ROW = re.compile(
    r"^(?P<call>\d{4}-\d{5})\s+"
    r"(?P<date>\d{2}/\d{2}/\d{4})\s+"
    r"(?P<time>\d{4})\s+"
    r"(?P<reason>.+)$"
)

DISPATCH_FIELDS = ["Call_Number", "Date", "Time", "Reason_Action_Taken"]


def parse_dispatch_log(pdf_path):
    with pdfplumber.open(pdf_path) as pdf:
        lines = []
        for page in pdf.pages:
            lines.extend((page.extract_text() or "").split("\n"))

    records = []
    for raw in lines:
        line = raw.strip()
        if not line:
            continue

        row = DISPATCH_ROW.match(line)
        if row:
            records.append({
                "Call_Number": row["call"],
                "Date": row["date"],
                "Time": row["time"],
                "Reason_Action_Taken": row["reason"].strip(),
            })
            continue

        # Not a new record and not a header: it is the tail of the previous
        # reason, wrapped onto its own line.
        if records and not line.startswith(("CALL NUM", "Town of", "CALLS FOR")):
            records[-1]["Reason_Action_Taken"] += " " + line

    return records


# ---------------------------------------------------------------------------

JOBS = [
    ("Ashfield_Hollow_School_Arrests_2021.pdf", "Ashfield Hollow",
     parse_arrest_log, ARREST_FIELDS),
    ("NorthBrantley_PD_schoolrelated.pdf", "North Brantley",
     parse_arrest_log, ARREST_FIELDS),
    ("Wexmoor_Records_Response_redacted.pdf", "Wexmoor",
     parse_arrest_log, ARREST_FIELDS),
    ("Cobbs_Ferry_CFS_export.pdf", "Cobbs Ferry",
     parse_dispatch_log, DISPATCH_FIELDS),
]


def main():
    os.makedirs(OUT, exist_ok=True)
    total = 0

    for filename, town, parser, fields in JOBS:
        path = os.path.join(SRC, filename)
        rows = parser(path)
        out_name = town.replace(" ", "_") + ".csv"
        out_path = os.path.join(OUT, out_name)

        with open(out_path, "w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=fields + ["Source_File", "Town",
                                                             "Extraction_Method",
                                                             "Review_Status"])
            writer.writeheader()
            for row in rows:
                row = dict(row)
                row["Source_File"] = filename
                row["Town"] = town
                row["Extraction_Method"] = "regex_parsed"
                # Deterministic, but still unverified against the source page.
                row["Review_Status"] = "needs_review"
                writer.writerow(row)

        total += len(rows)
        print(f"{out_name:24s} {len(rows):3d} rows")

    print(f"\n{total} rows written to {os.path.normpath(OUT)}")
    print("Harrowgate is not here: it has no text layer and cannot be parsed.")


if __name__ == "__main__":
    main()
