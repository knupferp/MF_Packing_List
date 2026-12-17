"""Checks for the MF packing list (MFXIX Checkliste v2026.docx).

Run from the repository root:

    python3 -m unittest discover -s tests -v

Only the Python standard library is needed. The one-page check also needs
LibreOffice (soffice) and Poppler (pdfinfo); it is skipped when they are
not installed.
"""

import os
import re
import shutil
import subprocess
import tempfile
import unittest
import zipfile
from xml.dom import minidom

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCX = os.path.join(ROOT, "MFXIX Checkliste v2026.docx")

SOFFICE_CANDIDATES = [
    "soffice",
    "libreoffice",
    "/Applications/LibreOffice.app/Contents/MacOS/soffice",
]


def _document_xml():
    with zipfile.ZipFile(DOCX) as z:
        return z.read("word/document.xml").decode("utf-8")


def _paragraph_texts(xml):
    paras = re.findall(r"<w:p(?: [^>]*)?(?:/>|>.*?</w:p>)", xml, re.S)
    return ["".join(re.findall(r"<w:t[^>]*>([^<]*)</w:t>", p)) for p in paras]


def _find_soffice():
    for c in SOFFICE_CANDIDATES:
        path = shutil.which(c) or (c if os.path.isfile(c) else None)
        if path:
            return path
    return None


class TestDocumentStructure(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.xml = _document_xml()
        cls.texts = _paragraph_texts(cls.xml)
        cls.full_text = "\n".join(cls.texts)

    def test_docx_is_valid_zip_with_wellformed_xml(self):
        with zipfile.ZipFile(DOCX) as z:
            self.assertIsNone(z.testzip())
            for name in z.namelist():
                if name.endswith(".xml") or name.endswith(".rels"):
                    minidom.parseString(z.read(name))  # raises on bad XML

    def test_main_sections_present(self):
        for heading in [
            "Checkliste für den Fahrradurlaub v2026",
            "Wasserdichte Packtaschen",
            "Bekleidung:",
            "Orientierung + Papiere:",
            "Waschen + Pflegen + Apotheke:",
            "Fahrradausstattung:",
            "Sonstiges:",
            "Camping:",
            "Fahrradurlaub-Inspektion",
            "Spielregeln für die Männerfahrt",
            "Last not least, Fahrradtour Prinzipien:",
        ]:
            with self.subTest(heading=heading):
                self.assertTrue(
                    any(t.startswith(heading) for t in self.texts),
                    f"missing section: {heading}",
                )

    def test_spielregeln_directly_before_prinzipien(self):
        # Issue #1: the rules go directly before "Fahrradtour Prinzipien".
        idx = {t: i for i, t in enumerate(self.texts)}
        rules = idx["Spielregeln für die Männerfahrt"]
        principles = idx["Last not least, Fahrradtour Prinzipien:"]
        self.assertLess(rules, principles)
        between = [t for t in self.texts[rules + 1 : principles] if t.strip()]
        self.assertTrue(all(t.startswith("• ") for t in between),
                        "only rule bullets may sit between the two sections")

    def test_all_rules_present(self):
        for label in [
            "Helm und Licht:",
            "Verkehrsregeln:",
            "Handzeichen:",
            "Berechenbar fahren:",
            "Pannen:",
            "Zusammenbleiben:",
            "Eigene Gefahr:",
            "Respekt:",
        ]:
            with self.subTest(rule=label):
                self.assertIn("• " + label, self.full_text)

    def test_liability_text_unchanged(self):
        # Legal wording: must stay word for word.
        self.assertIn(
            "Die Teilnahme an der Männerfahrt erfolgt auf eigene Gefahr. "
            "Jeder ist für seine Fahrweise und den verkehrssicheren Zustand "
            "seines Fahrrads selbst verantwortlich. Für die Haftung der "
            "Organisatoren gelten die gesetzlichen Bestimmungen.",
            self.full_text,
        )

    def test_layout_is_landscape_three_columns(self):
        self.assertRegex(self.xml, r'<w:pgSz [^>]*w:orient="landscape"')
        self.assertRegex(self.xml, r'<w:cols w:num="3"')

    def test_no_manual_breaks(self):
        # Manual column/page breaks stop the columns from flowing and were
        # the reason the list did not fit on one page.
        self.assertNotIn('w:type="column"', self.xml)
        self.assertNotIn('w:type="page"', self.xml)

    def test_no_duplicate_items(self):
        items = [t.strip() for t in self.texts if t.startswith("• ")]
        dupes = sorted({i for i in items if items.count(i) > 1})
        self.assertEqual(dupes, [], f"duplicate list items: {dupes}")


@unittest.skipUnless(_find_soffice() and shutil.which("pdfinfo"),
                     "LibreOffice and pdfinfo are needed to count pages")
class TestOnePage(unittest.TestCase):
    def test_fits_on_one_page(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "checklist.docx")
            shutil.copy(DOCX, src)
            subprocess.run(
                [_find_soffice(), "--headless", "--convert-to", "pdf",
                 "--outdir", tmp, src],
                check=True, capture_output=True, timeout=180,
            )
            info = subprocess.run(
                ["pdfinfo", os.path.join(tmp, "checklist.pdf")],
                check=True, capture_output=True, text=True,
            ).stdout
            pages = int(re.search(r"Pages:\s+(\d+)", info).group(1))
            self.assertEqual(pages, 1, "the checklist must fit on one page")


if __name__ == "__main__":
    unittest.main()
