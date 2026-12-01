#!/usr/bin/env python3
"""Regenerate the participants table in participants.html.

Usage:
    python3 tools/update_participants.py path/to/registration_export.csv

Inputs
  * The Google Form export (File > Download > CSV of the "Form Responses 1" sheet).
    Only the "First name", "Last name" and "Institution" columns are used.
    DO NOT commit this export: it contains e-mails and dietary/accessibility data.
  * speakers.html: every invited speaker is added (rows containing "TBD" are skipped).
    For speakers who also registered, the institution on speakers.html is used.
  * data/institution_fixes.csv: raw institution -> corrected spelling.
  * data/exclude.csv: people (last,first) to leave out, e.g. cancellations.

Output
  * The table between <!-- PARTICIPANTS:START --> and <!-- PARTICIPANTS:END -->
    in participants.html, sorted by last name, then first name.
"""
import csv
import html
import re
import sys
import unicodedata
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGE = ROOT / "participants.html"
SPEAKERS = ROOT / "speakers.html"
FIXES = ROOT / "data" / "institution_fixes.csv"
EXCLUDE = ROOT / "data" / "exclude.csv"
START, END = "<!-- PARTICIPANTS:START -->", "<!-- PARTICIPANTS:END -->"


def clean(s):
    s = unicodedata.normalize("NFC", s or "")
    return re.sub(r"\s+", " ", s).strip()


def fold(s):
    """Accent- and case-insensitive key used for sorting and de-duplication."""
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9 ]", "", s.casefold()).strip()


def fix_case(name):
    """Turn ALL-CAPS or all-lowercase names into Title Case; leave mixed case alone."""
    letters = [c for c in name if c.isalpha()]
    if not letters or len(letters) <= 2:
        return name
    if name.isupper() or name.islower():
        return re.sub(r"[^\s\-']+", lambda m: m.group(0)[:1].upper() + m.group(0)[1:].lower(), name)
    return name


def load_fixes():
    if not FIXES.exists():
        return {}
    with FIXES.open(encoding="utf-8") as f:
        return {clean(r["raw"]): clean(r["fixed"]) for r in csv.DictReader(f)}


def load_exclude():
    if not EXCLUDE.exists():
        return set()
    with EXCLUDE.open(encoding="utf-8") as f:
        return {(fold(r["last"]), fold(r["first"])) for r in csv.DictReader(f)}


class SpeakerParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows, self.row, self.cell, self.in_td = [], None, "", False

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self.row = []
        elif tag == "td" and self.row is not None:
            self.in_td, self.cell = True, ""

    def handle_endtag(self, tag):
        if tag == "td" and self.in_td:
            self.row.append(clean(self.cell))
            self.in_td = False
        elif tag == "tr" and self.row is not None:
            if len(self.row) >= 2:
                self.rows.append(self.row)
            self.row = None

    def handle_data(self, data):
        if self.in_td:
            self.cell += data


def load_speakers():
    p = SpeakerParser()
    p.feed(SPEAKERS.read_text(encoding="utf-8"))
    out = []
    for name, inst, *_ in p.rows:
        if "TBD" in name.upper() or "TBD" in inst.upper():
            continue
        name = clean(name.replace("*", ""))
        first, _, last = name.rpartition(" ")
        if not first:
            continue
        out.append((last, first, inst))
    return out


def load_registrations(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        cols = {clean(k).lower(): k for k in reader.fieldnames}
        need = ["first name", "last name", "institution"]
        missing = [c for c in need if c not in cols]
        if missing:
            sys.exit(f"Missing column(s) in export: {missing}")
        for r in reader:
            first = fix_case(clean(r[cols["first name"]]))
            last = fix_case(clean(r[cols["last name"]]))
            if first or last:
                yield last, first, clean(r[cols["institution"]])


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    fixes, exclude = load_fixes(), load_exclude()

    people = {}  # key -> (last, first, institution); later registrations overwrite earlier
    for last, first, inst in load_registrations(sys.argv[1]):
        people[(fold(last), fold(first))] = (last, first, fixes.get(inst, inst))
    n_reg = len(people)
    for last, first, inst in load_speakers():  # speakers page wins
        people[(fold(last), fold(first))] = (last, first, inst)

    rows = [v for k, v in people.items() if k not in exclude]
    rows.sort(key=lambda r: (fold(r[0]), fold(r[1])))

    body = "\n".join(
        f"      <tr><td>{html.escape(l, quote=False)}</td><td>{html.escape(f, quote=False)}</td><td>{html.escape(i, quote=False)}</td></tr>"
        for l, f, i in rows
    )
    block = f"""{START}
  <p class="participants-count">{len(rows)} participants (including invited speakers).</p>
  <input type="search" id="participants-filter" class="participants-filter" placeholder="Search by name or institution" aria-label="Search participants">
  <table class="participants-table" id="participants-table">
    <thead>
      <tr><th>Last name</th><th>First name</th><th>Institution</th></tr>
    </thead>
    <tbody>
{body}
    </tbody>
  </table>
  {END}"""

    page = PAGE.read_text(encoding="utf-8")
    if START not in page or END not in page:
        sys.exit("Markers not found in participants.html")
    page = re.sub(re.escape(START) + r".*?" + re.escape(END), lambda _: block, page, flags=re.S)
    PAGE.write_text(page, encoding="utf-8")
    print(f"{n_reg} unique registrants, {len(rows)} participants written to {PAGE.name}")


if __name__ == "__main__":
    main()
