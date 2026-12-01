"""Read every PDF and report how much extractable text each one has."""

import glob
import os

import pdfplumber

for path in sorted(glob.glob("source_documents/*.pdf")):
    with pdfplumber.open(path) as pdf:
        pages = len(pdf.pages)
        text = "\n".join((p.extract_text() or "") for p in pdf.pages)
    print(f"{len(text):6d} chars  {pages} page(s)  {os.path.basename(path)}")
    if not text.strip():
        print("         ^ no text layer: this one cannot be parsed")
