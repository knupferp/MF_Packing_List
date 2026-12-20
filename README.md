# MF_Packing_List
MF packing list

This is the master of all master files for the MF packing list.

## Contents

- `MFXIX Checkliste v2026.docx`: the packing list. It is one landscape A4 page in three columns:
  - packing list: Packtaschen, Bekleidung, Papiere, Pflege + Apotheke, Fahrradausstattung, Sonstiges, Camping
  - Fahrradurlaub-Inspektion: what to check on the bike before the tour
  - Spielregeln für die Männerfahrt: riding rules, Eigene Gefahr (participation at your own risk) and Respekt (code of conduct)
  - Fahrradtour Prinzipien
- `tests/`: automatic checks for the list

## Editing the list

- **Keep it to one page.** If you add something, shorten something else.
- Don't insert manual column or page breaks. The three columns flow into each other, so the text balances on its own.
- Keep the liability text under "Eigene Gefahr" word for word. The tests check it.

## Tests

Run the tests from the repository root after every change to the list:

```bash
python3 -m unittest discover -s tests -v
```

They need only Python 3 and check that:

- the file is a valid Word document
- all sections are there, and the Spielregeln come directly before the Fahrradtour Prinzipien
- all rules are there and the liability text is unchanged
- the layout is landscape with three columns and has no manual breaks
- no item appears twice
- the list fits on one page

The one-page check needs LibreOffice and `pdfinfo` (Poppler). On macOS:
`brew install --cask libreoffice && brew install poppler`.
Without them, that test is skipped. Word may lay out the page slightly
differently from LibreOffice, so check the page in Word before printing.

GitHub Actions runs all tests, including the one-page check, on every push
and pull request (`.github/workflows/checklist.yml`). Each run also keeps the
rendered PDF as a download (`checklist-pdf`) so you can look at the page.
