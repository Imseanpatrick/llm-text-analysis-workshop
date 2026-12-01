"""Apply the redaction policy to the extracted rows, then audit the result.

The real project's policy: name, home address, date of birth, Social Security
number and phone number removed from every column for every individual, with
officers acting in an official capacity the sole exception. Applied uniformly,
to every document --- including the ones the originating department said were
already redacted.

That last clause is the whole point. A redaction policy that depends on the
source document having been redacted properly is not a policy.

The script runs two passes, because one is not enough:

  Pass 1 does what you would write first --- clear the structured fields, and
         sweep free text with a pattern for the name form you noticed.
  Pass 2 re-reads every narrative looking for anything name-shaped the first
         pass left behind, and reports it rather than fixing it.

In the real project a first pass over one 600-row file left more than thirty
names in place, all of them in free-text columns. The re-read became a required
last step rather than an optional check.

Run:  python3 redact.py
Out:  ../structured_output/redacted/*.csv
"""

import os
import re

import pandas as pd

from parse_sources import OUT

REDACTED_DIR = os.path.join(OUT, "redacted")

# Structured fields: unambiguous, so this part is complete by construction.
CLEAR_FIELDS = {
    "Address": "[ADDRESS REDACTED]",
    "DOB": "[DOB REDACTED]",
    "Contact_Phone": "[PHONE REDACTED]",
}

# The free-text sweep. This is written against the name form that is easiest to
# see in the data --- an initial, a period, a surname --- which is exactly why
# it is not sufficient.
INITIAL_SURNAME = re.compile(r"\b[A-Z]\.\s[A-Z][A-Za-z'’\-]+")

# Officers in official capacity are the one exception, and they are referenced
# by rank, so the audit below has to know not to flag them.
RANKS = ("Sgt.", "Ofc.", "Det.", "Lt.", "Cpl.")

# Abbreviations that end in a period without ending a sentence. Miss these and
# the word after them looks sentence-initial, so "Mrs. Ellery" slips through.
ABBREVIATIONS = RANKS + ("Mrs.", "Mr.", "Ms.", "Dr.")

# Capitalized words that are not names.
NOT_NAMES = {
    "Parent", "Guardian", "Student", "Reporting", "Officer", "No", "On",
    "The", "Mrs", "Mr", "Ms", "Mrs.", "Mr.", "Ms.", "Redacted", "Name",
}

TOWN_FILES = ["Ashfield_Hollow.csv", "North_Brantley.csv", "Wexmoor.csv",
              "Cobbs_Ferry.csv"]


def pass_one(df):
    """Clear the structured fields and sweep the obvious name form."""
    cleared = 0
    for field, placeholder in CLEAR_FIELDS.items():
        if field not in df.columns:
            continue
        cleared += int((df[field].astype(str).str.strip() != "").sum())
        df[field] = df[field].mask(df[field].astype(str).str.strip() != "",
                                   placeholder)

    swept = 0
    if "Narrative" in df.columns:
        swept = int(df["Narrative"].astype(str)
                    .apply(lambda t: len(INITIAL_SURNAME.findall(t))).sum())
        df["Narrative"] = df["Narrative"].astype(str).apply(
            lambda t: INITIAL_SURNAME.sub("[NAME REDACTED]", t))
    return cleared, swept


def audit(text):
    """Return capitalized tokens in `text` that look like names nobody cleared.

    Deliberately crude: a capitalized word that is not sentence-initial, is not
    a rank, does not directly follow a rank, and is not on the short list of
    capitalized non-names. It over-reports rather than under-reports, which is
    the correct direction for a check whose job is to stop a release.
    """
    found = []
    # The placeholder this script writes is itself capitalized; don't flag it.
    tokens = re.findall(r"\S+", text.replace("[NAME REDACTED]", "_"))
    for i, tok in enumerate(tokens):
        word = tok.strip("(),.;:[]")
        if not re.fullmatch(r"[A-Z][A-Za-z'’\-]+", word):
            continue
        if word in NOT_NAMES or tok in RANKS:
            continue
        if i > 0 and tokens[i - 1] in RANKS:      # the officer exception
            continue
        if i == 0 or (tokens[i - 1].endswith((".", "!", "?"))
                      and tokens[i - 1] not in ABBREVIATIONS):
            continue                               # sentence-initial
        found.append(word)
    return found


def main():
    os.makedirs(REDACTED_DIR, exist_ok=True)
    summary = []

    for name in TOWN_FILES:
        df = pd.read_csv(os.path.join(OUT, name), keep_default_na=False)
        town = df["Town"].iloc[0]

        cleared, swept = pass_one(df)

        leftovers = {}
        if "Narrative" in df.columns:
            for i, text in df["Narrative"].astype(str).items():
                hits = audit(text)
                if hits:
                    leftovers[i] = hits

        clean = len(leftovers) == 0
        df["Review_Status"] = ("needs_review" if clean
                               else "hold_redaction_incomplete")
        df.to_csv(os.path.join(REDACTED_DIR, name), index=False)

        summary.append((town, cleared, swept, len(leftovers), len(df)))

        print(f"{town}")
        print(f"  pass 1: cleared {cleared} structured field values, "
              f"removed {swept} names from narrative text")
        if clean:
            print("  pass 2: no name-shaped text remaining\n")
        else:
            print(f"  pass 2: {len(leftovers)} of {len(df)} narratives still "
                  f"contain name-shaped text")
            for i, hits in list(leftovers.items())[:6]:
                print(f"          row {i}: {', '.join(hits)}")
                print(f"                  {df['Narrative'].iloc[i]}")
            print()

    print("-" * 72)
    held = [t for t, _, _, miss, _ in summary if miss]
    if not held:
        print("All documents passed the second read.")
        return

    for town in held:
        print(f"{town}: HOLD. Stamped hold_redaction_incomplete.")
    print()
    print("The sweep in pass 1 is not broken --- it does exactly what it says.")
    print("It was written against one name form, and the narratives use four.")
    print("A row count would not have caught this and neither would a spot")
    print("check of the first few rows.")
    print()
    print("This is where the pipeline stops. What happens to a held document")
    print("is a human decision, and the decision gets written down rather")
    print("than assumed --- including the decision to continue.")


if __name__ == "__main__":
    main()
