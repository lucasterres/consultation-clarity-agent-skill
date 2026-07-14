from __future__ import annotations

import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "consultation-clarity"
SCRIPTS = SKILL / "scripts"
HEADACHE = ROOT / "examples" / "synthetic-headache-case.json"
SHOULDER = ROOT / "examples" / "synthetic-shoulder-case.json"
FIXTURE = ROOT / "examples" / "attachments" / "synthetic-shoulder-image.png"


def load_module(name: str):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


VALIDATE = load_module("validate_record")
PREPARE = load_module("prepare_images")


class ConsultationClarityTests(unittest.TestCase):
    maxDiff = None

    def run_script(self, script: str, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run([sys.executable, str(SCRIPTS / script), *args], cwd=ROOT, check=False, capture_output=True, text=True)

    def record(self, path: Path = HEADACHE) -> dict:
        return json.loads(path.read_text(encoding="utf-8"))

    def render(self, record: dict, directory: Path, *flags: str) -> subprocess.CompletedProcess[str]:
        source = directory / "record.json"
        source.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
        return self.run_script("render_report.py", str(source), "--output-dir", str(directory / "report"), *flags)

    def docx_text(self, path: Path) -> str:
        from docx import Document
        document = Document(path)
        values = [p.text for p in document.paragraphs]
        for table in document.tables:
            values.extend(cell.text for row in table.rows for cell in row.cells)
        return "\n".join(values)

    def test_skill_manifest_and_openai_metadata(self):
        result = self.run_script("check_skill.py", str(SKILL))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("$consultation-clarity", (SKILL / "agents" / "openai.yaml").read_text(encoding="utf-8"))

    def test_valid_synthetic_records(self):
        for path in (HEADACHE, SHOULDER):
            with self.subTest(path=path.name):
                result = self.run_script("validate_record.py", str(path))
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_missing_required_json_field(self):
        data = self.record(); del data["chief_concern"]
        errors, _ = VALIDATE.validate_data(data)
        self.assertTrue(any("chief_concern" in error for error in errors))

    def test_invalid_provenance_value(self):
        data = self.record(); data["provenance"][0]["source_type"] = "internet_guess"
        errors, _ = VALIDATE.validate_data(data)
        self.assertTrue(any("source_type" in error for error in errors))

    def test_invalid_confirmation_status(self):
        data = self.record(); data["meta"]["confirmation_status"] = "assumed_confirmed"
        errors, _ = VALIDATE.validate_data(data)
        self.assertTrue(any("confirmation_status" in error for error in errors))

    def test_invalid_verification_status(self):
        data = self.record(); data["provenance"][0]["verification_status"] = "medically_verified"
        errors, _ = VALIDATE.validate_data(data)
        self.assertTrue(any("verification_status" in error for error in errors))

    def test_urgent_advice_precedes_routine_intake(self):
        skill = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.assertLess(skill.index("Check the latest information for urgent warning signs"), skill.index("Infer the mode"))
        safety = (SKILL / "references" / "safety-and-boundaries.md").read_text(encoding="utf-8")
        self.assertIn("Do not bury urgent advice", safety)

    def test_contradiction_preserved(self):
        data = self.record(SHOULDER)
        with tempfile.TemporaryDirectory() as tmp:
            result = self.render(data, Path(tmp))
            self.assertEqual(result.returncode, 0, result.stderr)
            output = (Path(tmp) / "report" / "consultation-brief.md").read_text(encoding="utf-8")
            self.assertIn("November 2025", output); self.assertIn("December 2025", output)

    def test_medication_strength_and_negation_preserved(self):
        data = self.record()
        with tempfile.TemporaryDirectory() as tmp:
            result = self.render(data, Path(tmp), "--docx")
            self.assertEqual(result.returncode, 0, result.stderr)
            base = Path(tmp) / "report"
            for content in ((base / "consultation-brief.md").read_text(encoding="utf-8"), self.docx_text(base / "consultation-brief.docx")):
                self.assertIn("500 mg", content)
                self.assertIn("no clinician-confirmed headache diagnosis", content)

    def test_anonymization_fields_email_phone_url_and_unicode(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp); source = base / "in.json"; output = base / "out.json"
            data = self.record(); data["patient"] = {"full_name": "Synthetic Example", "patient_id": "ABC-123"}
            data["chief_concern"] = "Dor — ação. Contact test@example.org, +351 910 000 000, MRN: AB-12345 or https://example.org/private."
            source.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            result = self.run_script("anonymize_record.py", str(source), "--output", str(output))
            self.assertEqual(result.returncode, 0, result.stderr)
            cleaned = output.read_text(encoding="utf-8")
            self.assertNotIn("Synthetic Example", cleaned); self.assertNotIn("ABC-123", cleaned)
            self.assertIn("[REDACTED EMAIL]", cleaned); self.assertIn("[REDACTED PHONE]", cleaned); self.assertIn("[REDACTED URL]", cleaned)
            self.assertIn("[REDACTED IDENTIFIER]", cleaned)
            self.assertIn("Dor — ação", cleaned); self.assertIn("manual review", cleaned)

    def test_markdown_html_json_generation_and_status(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = self.render(self.record(), Path(tmp))
            self.assertEqual(result.returncode, 0, result.stderr)
            base = Path(tmp) / "report"
            for name in ("structured-history.json", "consultation-brief.md", "consultation-brief.html"):
                self.assertGreater((base / name).stat().st_size, 100)
            md = (base / "consultation-brief.md").read_text(encoding="utf-8")
            html = (base / "consultation-brief.html").read_text(encoding="utf-8")
            self.assertIn("Confirmed by the patient", md); self.assertIn("Clinician review not recorded", html)
            self.assertIn("This AI-assisted consultation brief", md)

    def test_portuguese_spanish_and_non_latin_unicode_rendering(self):
        cases = [("pt-PT", "Dor recorrente — não contínua"), ("es", "Dolor intermitente; no constante"), ("ar", "ألم متقطع وليس مستمرًا")]
        for language, phrase in cases:
            with self.subTest(language=language), tempfile.TemporaryDirectory() as tmp:
                data = self.record(); data["meta"]["report_language"] = language; data["chief_concern"] = phrase; data["executive_summary"] = phrase
                result = self.render(data, Path(tmp), "--docx")
                self.assertEqual(result.returncode, 0, result.stderr)
                html_text = (Path(tmp) / "report" / "consultation-brief.html").read_text(encoding="utf-8")
                self.assertIn(phrase, html_text)
                self.assertIn('dir="rtl"', html_text) if language == "ar" else self.assertIn('dir="ltr"', html_text)
                self.assertIn(phrase, self.docx_text(Path(tmp) / "report" / "consultation-brief.docx"))

    def test_pdf_and_docx_generation(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = self.render(self.record(), Path(tmp), "--pdf", "--docx")
            self.assertEqual(result.returncode, 0, result.stderr)
            base = Path(tmp) / "report"
            self.assertGreater((base / "consultation-brief.pdf").stat().st_size, 1000)
            self.assertGreater((base / "consultation-brief.docx").stat().st_size, 1000)

    def test_report_without_photographs(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = self.render(self.record(), Path(tmp), "--docx", "--include-images")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertNotIn("Patient-Provided Photographs", (Path(tmp) / "report" / "consultation-brief.md").read_text(encoding="utf-8"))

    def make_images(self, directory: Path, count: int) -> list[dict]:
        from PIL import Image, ImageDraw
        records = []
        for index in range(count):
            path = directory / f"fixture-{index}.png"
            image = Image.new("RGB", (400 + index * 10, 250), "white")
            ImageDraw.Draw(image).text((20, 100), "SYNTHETIC TEST IMAGE — NOT A REAL PATIENT", fill="black")
            image.save(path)
            records.append({"id": f"image-{index+1:03d}", "file_path": str(path), "source_type": "patient_uploaded", "verification_status": "confirmed_by_user", "captured_date": f"2026-07-{12-index:02d}" if index < 2 else None, "captured_date_display": None, "captured_date_approximate": False, "subject": f"synthetic fixture {index+1}", "body_region": None, "side": None, "patient_description": "Synthetic layout fixture.", "visible_features": [], "privacy_review": {"reviewed": True, "possible_identifiers": [], "exif_removed": False}, "include_in_report": True})
        return records

    def test_one_and_several_photographs_captions_and_order(self):
        for count in (1, 5):
            with self.subTest(count=count), tempfile.TemporaryDirectory() as tmp:
                base = Path(tmp); data = self.record(); data["images"] = self.make_images(base, count)
                result = self.render(data, base, "--docx", "--include-images")
                self.assertEqual(result.returncode, 0, result.stderr)
                md = (base / "report" / "consultation-brief.md").read_text(encoding="utf-8")
                self.assertIn("Not clinically interpreted", md); self.assertIn("Source: patient-uploaded photograph", md)
                if count > 1:
                    self.assertLess(md.index("fixture 2"), md.index("fixture 1"))
                self.assertEqual(len(list((base / "report" / "report-images").glob("*.jpg"))), count)

    def test_missing_image_file_fails_clearly(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = self.record(SHOULDER); data["images"][0]["file_path"] = "attachments/missing.png"
            result = self.render(data, Path(tmp), "--include-images")
            self.assertNotEqual(result.returncode, 0); self.assertIn("Image file not found", result.stderr)

    def test_unsupported_image_format(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "image.bmp"; source.write_bytes(b"BM")
            result = self.run_script("prepare_images.py", str(source), "--output-dir", str(Path(tmp) / "out"))
            self.assertNotEqual(result.returncode, 0); self.assertIn("Unsupported image format", result.stdout)

    def test_large_image_resizing_and_exif_removal(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp); source = base / "large.jpg"
            image = Image.new("RGB", (3000, 1000), "white")
            exif = image.getexif(); exif[270] = "SYNTHETIC IDENTIFIER METADATA"
            image.save(source, exif=exif)
            meta = PREPARE.prepare_image(source, base / "out", 1, max_width=800)
            with Image.open(meta["output"]) as prepared:
                self.assertEqual(prepared.width, 800); self.assertEqual(prepared.height, 267)
                self.assertFalse(prepared.getexif())
            self.assertTrue(meta["privacy_review_required"]); self.assertFalse(meta["cropped"])

    def test_exif_orientation_correction(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp); source = base / "oriented.jpg"
            image = Image.new("RGB", (120, 240), "white"); exif = image.getexif(); exif[274] = 6; image.save(source, exif=exif)
            meta = PREPARE.prepare_image(source, base / "out", 1)
            with Image.open(meta["output"]) as prepared:
                self.assertEqual(prepared.size, (240, 120))

    def test_no_anatomical_diagram_or_patient_name_filename(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = self.record(); data["patient"] = {"full_name": "Synthetic Name"}
            result = self.render(data, Path(tmp))
            self.assertEqual(result.returncode, 0, result.stderr)
            names = [path.name for path in (Path(tmp) / "report").iterdir()]
            self.assertFalse(any("Synthetic" in name for name in names))
            content = (Path(tmp) / "report" / "consultation-brief.html").read_text(encoding="utf-8").lower()
            for prohibited in ("foot diagram", "body silhouette", "anatomical diagram", "symptom map"):
                self.assertNotIn(prohibited, content)

    def test_no_silent_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp); first = self.render(self.record(), base)
            self.assertEqual(first.returncode, 0, first.stderr)
            second = self.run_script("render_report.py", str(base / "record.json"), "--output-dir", str(base / "report"))
            self.assertNotEqual(second.returncode, 0); self.assertIn("already exists", second.stderr)

    def test_disclaimer_confirmation_and_clinician_notes(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = self.render(self.record(), Path(tmp), "--docx")
            self.assertEqual(result.returncode, 0, result.stderr)
            content = self.docx_text(Path(tmp) / "report" / "consultation-brief.docx")
            self.assertIn("Confirmed by the patient", content); self.assertIn("Clinician review not recorded", content)
            self.assertIn("Clinician Notes", content); self.assertIn("does not imply that a clinician has reviewed", content)
            self.assertIn("not a diagnosis, prescription, clinical validation", content)
            from docx import Document
            document = Document(Path(tmp) / "report" / "consultation-brief.docx")
            self.assertTrue(any(p.style.name.startswith("Heading") for p in document.paragraphs))
            self.assertGreater(len(document.tables), 2)

    def test_cross_format_key_content_consistency(self):
        from pypdf import PdfReader
        with tempfile.TemporaryDirectory() as tmp:
            result = self.render(self.record(), Path(tmp), "--pdf", "--docx")
            self.assertEqual(result.returncode, 0, result.stderr)
            base = Path(tmp) / "report"
            sources = [
                (base / "consultation-brief.md").read_text(encoding="utf-8"),
                (base / "consultation-brief.html").read_text(encoding="utf-8"),
                self.docx_text(base / "consultation-brief.docx"),
                "\n".join(page.extract_text() or "" for page in PdfReader(base / "consultation-brief.pdf").pages),
            ]
            for value in ("Patient Consultation Brief", "500 mg", "Paracetamol / acetaminophen", "1 May 2026", "patient_reported", "Which features of this pattern"):
                for source in sources:
                    self.assertIn(value, " ".join(source.split()))

    def test_absence_of_prohibited_diagnostic_and_medication_claims(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = self.render(self.record(), Path(tmp))
            self.assertEqual(result.returncode, 0, result.stderr)
            content = (Path(tmp) / "report" / "consultation-brief.md").read_text(encoding="utf-8").lower()
            for claim in ("the patient should take", "you should stop", "diagnosis: migraine", "80% likely", "clinically approved", "medically certified"):
                self.assertNotIn(claim, content)

    def test_installation_path_logic(self):
        shell = (ROOT / "install.sh").read_text(encoding="utf-8")
        powershell = (ROOT / "install.ps1").read_text(encoding="utf-8")
        for path in (".claude/skills", ".agents/skills"):
            self.assertIn(path, shell)
        self.assertIn(".claude\\skills", powershell); self.assertIn(".agents\\skills", powershell)


if __name__ == "__main__":
    unittest.main()
