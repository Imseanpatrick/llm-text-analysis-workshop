"""Generate the synthetic sample dataset for the LLM text-analysis module.

WHY THIS SCRIPT EXISTS
----------------------
The workshop task is modeled on the Cradle-2-Prison (C2P) project, which works
with school-related arrest and referral records obtained by public-records
request. Those real records contain names, dates of birth, SSNs, home
addresses, school names and juvenile flags, so they cannot be distributed to
workshop participants or sent to a third-party API.

Every row below is generated from templates written by hand. No real record,
and no field of a real record, is copied here. What is carried over from the
real data is only its *shape*: the kinds of categories that appear, and the
stylistic messiness that makes the classification task hard --- inconsistent
capitalization, department-specific abbreviations, Massachusetts General Law
citations appended to some charges but not others, dispatch-log prose mixed in
with formal charge language, and occasional misspellings.

Run:  python3 make_sample_data.py
Out:  sample_school_incidents.csv
"""

import csv
import random

SEED = 20261202
N_ROWS = 400
LABELED_FRACTION = 0.30
OUT = "sample_school_incidents.csv"

# Fictional towns. Massachusetts-sounding but not real C2P towns.
TOWNS = [
    "Ashfield Hollow", "North Brantley", "Wexmoor", "Cobbs Ferry",
    "Taunton Mills", "Harrowgate", "South Pelham", "Stillwater Bay",
    "Marbury", "East Fenwick",
]

SCHOOL_YEARS = ["2018-19", "2019-20", "2020-21", "2021-22", "2022-23"]

# Which records-management template a row came out of. In the real project this
# drives a lot of the formatting variation, so it is kept as a column here.
SOURCE_FORMATS = ["arrest_log", "dispatch_911_log", "arrest_status_report",
                  "officers_narrative", "simple_arrest_table"]

# ----------------------------------------------------------------------------
# Templates, grouped by the category a human coder would assign.
# The point of the exercise is that these are NOT separable by keyword alone:
# "A&B" and "assault and battery" and "A&B DW" are the same family, "not
# criminal disturbance" is a service call and not an offense, and a behavioral
# health component shows up across several categories.
# ----------------------------------------------------------------------------

TEMPLATES = {
    "assault": [
        "A&B",
        "A&B.",
        "ASSAULT AND BATTERY",
        "Assault and Battery",
        "A&B DW",
        "A&B WITH DANGEROUS WEAPON",
        "A&B WITH DANGEROUS WEAPON C265 S15A",
        "ASSAULT W/DANGEROUS WEAPON C265 S15B",
        "A&B ON PUBLIC EMPLOYEE",
        "A & B on school staff member",
        "SIMPLE ASSAULT",
        "FIGHT IN CAFETERIA. TWO STUDENTS SEPARATED BY SRO.",
        "Report of a fight in the parking lot.",
        "ASSAULT, AGGRAVATED",
        "THREAT TO COMMIT CRIME",
        "THREATS",
        "Threats made toward another student.",
        "HARASSMENT, CRIMINAL",
        "HARASSMENT",
    ],
    "weapons": [
        "CARRYING A GUN OR WEAPON ON CAMPUS C269 S10",
        "WEAPON POSS ON SCHOOL PROPERTY",
        "ORDINANCE :WEAPON POSS ON SCHOOL PROPERTY/BUILDING",
        "VIO CITY KNIFE ORDINANCE",
        "Knife ordinance violation.",
        "POSSESSION OF A DANGEROUS WEAPON",
        "DANGEROUS WEAPON ON SCHOOL GROUNDS",
        "Student found in possession of a folding knife.",
        "FIREARM, POSSESS WITHOUT FID CARD",
    ],
    "drugs_alcohol": [
        "DRUG, POSSESS TO DISTRIB CLASS D C94C S32C",
        "DRUG VIOLATION NEAR SCHOOL/PARK C94C S32J",
        "DRUG / NARCOTIC VIOLATIONS",
        "POSSESSION CLASS D",
        "Poss. Class D",
        "NOT CRIMINAL MARIJUANA POSS",
        "ORD VIOL : OPEN CONTAINER (ALCOHOL)",
        "MINOR IN POSSESSION OF ALCOHOL",
        "Vape device confiscated, suspected THC.",
        "DRUG PARAPHERNALIA, POSSESS",
    ],
    "property": [
        "VANDALIZE PROPERTY",
        "DESTRUCTION OF PROPERTY -$250, MALICIOUS",
        "DESTRUCTION OF PROPERTY +$1200, MALICIOUS",
        "Malicious destruction of property.",
        "TRESPASS C266 S120",
        "TRESPASS",
        "TRESPASSING",
        "Trespass after being told to leave school grounds.",
        "LARCENY UNDER $1200",
        "LARCENY FROM A BUILDING",
        "SHOPLIFTING BY ASPORTATION",
        "GRAFFITI / TAGGING ON SCHOOL BUILDING",
        "BREAKING AND ENTERING DAYTIME FOR FELONY",
    ],
    "disorder": [
        "DISORDERLY CONDUCT C272 S53",
        "DISORDERLY CONDUCT",
        "Disorderly.",
        "DISTURBING A SCHOOL ASSEMBLY C272 S40",
        "DISTURBING THE PEACE",
        "Loud disturbance in the hallway, dispersed.",
        "RESISTING ARREST C268 S32B",
        "RESISTING ARREST",
        "UNRULY BEHAVIOR, STUDENT RELEASED TO PARENT",
    ],
    "non_criminal_service": [
        "911 HANGUP.  OFFICER REPORTS MISDIAL.",
        "911 HANGUP.  OFFICER REPORT 911 MISDIAL.",
        "911 hangup, misdial confirmed.",
        "MEDICAL CALL.",
        "Medical call to the nurse's office.",
        "COMMERCIAL ALARM.  ALL SECURE.",
        "ALARM, ACCIDENTAL. BUILDING CHECKED, ALL SECURE.",
        "MINOR MOTOR VEHICLE ACCIDENT IN PARKING LOT.",
        "MOTOR VEHICLE ACCIDENT IN PARKING LOT.",
        "MOTOR VEHICLE ACCIDENT.",
        "NOT CRIMINAL DISTURBANCE",
        "Not criminal - disturbance, resolved on scene.",
        "WELL BEING CHECK. PARTY OK.",
        "LOST PROPERTY REPORT.",
        "ASSIST OTHER AGENCY.",
        "MISSING PERSON",
        "Student walked away from building, located safely.",
        "NONE",
        "STRAIGHT WARRANT",
        "WMS WARRANT",
    ],
}

# Rows whose text carries a behavioral health component. These sit on top of
# the category above --- a behavioral health call can be a service call, but it
# can also accompany a disorder or assault charge, which is the whole reason a
# keyword filter on "mental health" does badly here.
BH_TEMPLATES = {
    "non_criminal_service": [
        "PROTECTIVE CUSTODY",
        "Protective custody, transported for evaluation.",
        "SECTION 12 EVALUATION, TRANSPORTED TO HOSPITAL.",
        "MEDICAL CALL. STUDENT IN CRISIS, CRISIS TEAM NOTIFIED.",
        "Well being check, student reported feeling unsafe.",
        "Suicidal ideation reported by guidance counselor.",
        "MENTAL HEALTH CALL. NO CHARGES.",
        "Student experiencing panic episode, nurse and parent contacted.",
    ],
    "disorder": [
        "DISORDERLY CONDUCT. SUBJECT APPEARED TO BE IN CRISIS.",
        "Disturbance - student in emotional distress, de-escalated by SRO.",
        "UNRULY BEHAVIOR. CRISIS CLINICIAN RESPONDED, NO ARREST.",
    ],
    "assault": [
        "A&B. SUBJECT TRANSPORTED FOR MENTAL HEALTH EVALUATION.",
        "Assault and battery; student placed on a Section 12 afterward.",
        "THREAT TO COMMIT CRIME. SUBJECT EXPRESSED SUICIDAL STATEMENTS.",
    ],
}

# Occasional real-world noise.
TYPOS = {
    "DISORDERLY": "DISORDELY",
    "POSSESSION": "POSSESION",
    "DESTRUCTION": "DESTRUCTON",
    "DISTURBANCE": "DISTURBENCE",
}


def maybe_typo(text, rng):
    """One row in roughly twelve carries a transcription-style misspelling."""
    if rng.random() < 0.08:
        for right, wrong in TYPOS.items():
            if right in text:
                return text.replace(right, wrong, 1)
    return text


def maybe_pad(text, rng):
    """Departments pad fields inconsistently; some rows arrive double-spaced."""
    if rng.random() < 0.10:
        return text.replace(" ", "  ", 1)
    if rng.random() < 0.06:
        return "  " + text + " "
    return text


def main():
    rng = random.Random(SEED)
    rows = []

    categories = list(TEMPLATES)
    # Deliberately uneven, the way the real data is: service calls and assault
    # dominate, weapons are rare. This gives the evaluation step something
    # honest to talk about.
    weights = {
        "assault": 0.26,
        "non_criminal_service": 0.24,
        "property": 0.18,
        "disorder": 0.14,
        "drugs_alcohol": 0.12,
        "weapons": 0.06,
    }

    for i in range(1, N_ROWS + 1):
        category = rng.choices(categories, weights=[weights[c] for c in categories])[0]

        # Roughly one row in seven carries a behavioral health component.
        bh = False
        if category in BH_TEMPLATES and rng.random() < 0.22:
            text = rng.choice(BH_TEMPLATES[category])
            bh = True
        else:
            text = rng.choice(TEMPLATES[category])

        text = maybe_pad(maybe_typo(text, rng), rng)

        rows.append({
            "record_id": f"R{i:04d}",
            "town": rng.choice(TOWNS),
            "school_year": rng.choice(SCHOOL_YEARS),
            "source_format": rng.choice(SOURCE_FORMATS),
            "report_text": text,
            "offense_category": category,
            "behavioral_health_flag": "yes" if bh else "no",
        })

    # Hold most labels back. Participants classify the unlabeled rows with an
    # LLM and score themselves against the labeled ones, which mirrors the
    # labeled/unlabeled split in the other modules in this series.
    rng.shuffle(rows)
    n_labeled = int(len(rows) * LABELED_FRACTION)
    for row in rows[n_labeled:]:
        row["offense_category"] = ""
        row["behavioral_health_flag"] = ""

    rows.sort(key=lambda r: r["record_id"])

    with open(OUT, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    print(f"Wrote {OUT}: {len(rows)} rows, {n_labeled} labeled.")


if __name__ == "__main__":
    main()
