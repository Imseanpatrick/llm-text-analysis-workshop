"""Reconcile the extracted rows against the source documents, and log the run.

This is the half of the C2P pipeline that happens after parsing and before
anybody is allowed to call the data finished. Three things happen here:

  1. Every source document gets a row in a conversion log --- including the two
     that produced no records. A document that was looked at and excluded is a
     different thing from a document nobody opened, and only a log tells them
     apart.
  2. Each extracted row count is reconciled against the source page, by
     counting record headers in the raw text rather than trusting the parser's
     own total.
  3. One specific failure mode is demonstrated: a parser that silently
     truncates records without erroring and without changing the row count.

It runs with pandas and pdfplumber alone --- no API key, no AI tooling.

Run:  python3 verify_extraction.py
Out:  ../structured_output/conversion_log.csv
"""

import os

import pandas as pd
import pdfplumber

from parse_sources import (ARREST_HEADER, DISPATCH_ROW, SRC, OUT,
                           parse_dispatch_log)

# Every document that arrived, not only the ones that parsed. The last two
# produced zero rows for two completely different reasons, and the log has to
# say which.
DOCUMENTS = [
    ("Ashfield_Hollow_School_Arrests_2021.pdf", "Ashfield Hollow",
     "arrest_log", "regex_parsed", "Ashfield_Hollow.csv"),
    ("NorthBrantley_PD_schoolrelated.pdf", "North Brantley",
     "arrest_log", "regex_parsed", "North_Brantley.csv"),
    ("Wexmoor_Records_Response_redacted.pdf", "Wexmoor",
     "arrest_log", "regex_parsed", "Wexmoor.csv"),
    ("Cobbs_Ferry_CFS_export.pdf", "Cobbs Ferry",
     "dispatch_911_log", "regex_parsed", "Cobbs_Ferry.csv"),
    ("Harrowgate_SKM_C360i24030811220.pdf", "Harrowgate",
     "arrest_log_scanned", "not_extracted", None),
    ("South_Pelham_Arrest_Data_Request_2022.pdf", "South Pelham",
     "sro_mou", "excluded_no_records", None),
]

NOTES = {
    "Harrowgate_SKM_C360i24030811220.pdf":
        "No text layer. Cannot be parsed; requires reading the page as an image.",
    "South_Pelham_Arrest_Data_Request_2022.pdf":
        "Filename promises arrest data. Content is an SRO memorandum of "
        "understanding with no incident records.",
}


def raw_text(filename):
    with pdfplumber.open(os.path.join(SRC, filename)) as pdf:
        return "\n".join((p.extract_text() or "") for p in pdf.pages)


def count_headers(text, family):
    """Count record-start lines in the raw text, independent of the parser."""
    pattern = ARREST_HEADER if family == "arrest_log" else DISPATCH_ROW
    return sum(1 for line in text.split("\n") if pattern.match(line.strip()))


def naive_dispatch_parse(pdf_path):
    """The parser you write first: one line, one record. No continuations.

    It does not crash and it does not lose rows. It just quietly stores a
    truncated value wherever the source wrapped a long entry onto a second
    line --- which is the kind of error that survives every check except
    reading the output against the page.
    """
    with pdfplumber.open(pdf_path) as pdf:
        lines = []
        for page in pdf.pages:
            lines.extend((page.extract_text() or "").split("\n"))

    records = []
    for raw in lines:
        row = DISPATCH_ROW.match(raw.strip())
        if row:
            records.append(row["reason"].strip())
    return records


def main():
    # --- 1. Everything produced so far, in one dataframe ---------------------
    frames = [
        pd.read_csv(os.path.join(OUT, csv_name), keep_default_na=False)
        for *_, csv_name in DOCUMENTS if csv_name
    ]
    df = pd.concat(frames, ignore_index=True)

    print(f"{len(df)} rows from {df['Source_File'].nunique()} documents.\n")
    print(df.groupby("Town").size().to_string(), "\n")

    # --- 2. Reconcile each count against the source page ---------------------
    print("Reconciliation")
    print(f"  {'document':46s} {'parsed':>7s} {'in source':>10s}  ok")
    log_rows = []
    for filename, town, family, method, csv_name in DOCUMENTS:
        text = raw_text(filename)
        if csv_name:
            parsed = int((df["Source_File"] == filename).sum())
            in_source = count_headers(text, family)
            ok = parsed == in_source
            print(f"  {filename[:46]:46s} {parsed:7d} {in_source:10d}  "
                  f"{'yes' if ok else 'NO'}")
        else:
            parsed, in_source, ok = 0, 0, True

        log_rows.append({
            "Source_File": filename,
            "Town": town,
            "Format_Family": family,
            "Extraction_Method": method,
            "Chars_In_Text_Layer": len(text),
            "Rows_Extracted": parsed,
            "Record_Headers_In_Source": in_source,
            "Counts_Reconcile": "yes" if ok else "no",
            # Nothing here is verified. Reconciling counts proves no record was
            # dropped; it says nothing about whether the values are right.
            "Review_Status": "needs_review" if csv_name else method,
            "Note": NOTES.get(filename, ""),
        })
    print()

    # --- 3. The failure a row count cannot catch -----------------------------
    cobbs = os.path.join(SRC, "Cobbs_Ferry_CFS_export.pdf")
    naive = naive_dispatch_parse(cobbs)
    correct = [r["Reason_Action_Taken"] for r in parse_dispatch_log(cobbs)]

    print(f"Cobbs Ferry: naive parser {len(naive)} rows, "
          f"continuation-aware parser {len(correct)} rows.")
    print("Identical row counts. Now compare the values:\n")

    differing = [(n, c) for n, c in zip(naive, correct) if n != c]
    for n, c in differing:
        print(f"  stored:  {n}")
        print(f"  source:  {c}\n")
    print(f"{len(differing)} of {len(correct)} records silently truncated.")
    print("Nothing errored. The row count was right the whole time.\n")

    # --- 4. What the extraction deliberately did not do ----------------------
    offenses = df["Offense"].replace("", pd.NA).dropna()
    reasons = df["Reason_Action_Taken"].replace("", pd.NA).dropna()
    free_text = pd.concat([offenses, reasons])
    print(f"{free_text.nunique()} distinct offense / reason strings across "
          f"{len(free_text)} records.")
    print("Left exactly as the departments wrote them. Collapsing `A&B`,")
    print("`A&B.` and `ASSAULT AND BATTERY` into one value is a coding")
    print("decision, not an extraction step, and it does not belong in a file")
    print("that claims to be a faithful conversion of the source.\n")

    # --- 5. The log ----------------------------------------------------------
    log = pd.DataFrame(log_rows)
    out = os.path.join(OUT, "conversion_log.csv")
    log.to_csv(out, index=False)
    print(f"Wrote {os.path.normpath(out)}")
    print(log[["Source_File", "Extraction_Method", "Rows_Extracted",
               "Review_Status"]].to_string(index=False))


if __name__ == "__main__":
    main()
