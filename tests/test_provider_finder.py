from __future__ import annotations

import copy
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "consultation-clarity"
SCRIPTS = SKILL / "scripts"
PROVIDER_EXAMPLE = ROOT / "examples" / "synthetic-provider-options.json"
HEADACHE = ROOT / "examples" / "synthetic-headache-case.json"


def load_module(name: str):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


PROVIDER = load_module("provider_finder")


class ProviderFinderTests(unittest.TestCase):
    maxDiff = None

    def data(self) -> dict:
        return json.loads(PROVIDER_EXAMPLE.read_text(encoding="utf-8"))

    def provider(self, index: int = 0) -> dict:
        return copy.deepcopy(self.data()["provider_search"]["results"][index])

    def run_script(self, script: str, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPTS / script), *args],
            cwd=ROOT,
            check=False,
            capture_output=True,
            text=True,
        )

    def docx_text(self, path: Path) -> str:
        from docx import Document

        document = Document(path)
        values = [paragraph.text for paragraph in document.paragraphs]
        for table in document.tables:
            values.extend(cell.text for row in table.rows for cell in row.cells)
        return "\n".join(values)

    def test_provider_search_consent_is_required_and_no_search_before_consent(self):
        data = self.data()
        data["provider_search"]["consent_to_search"] = False
        errors, _ = PROVIDER.validate_provider_options(data)
        self.assertTrue(any("consent_to_search" in error for error in errors))
        reference = (SKILL / "references" / "provider-search.md").read_text(encoding="utf-8")
        self.assertIn("Before any live search", reference)
        self.assertIn("Silence or continued conversation is not consent", reference)

    def test_approximate_location_is_required_but_exact_address_is_not(self):
        data = self.data()
        location = data["provider_search"]["location"]
        self.assertEqual(location["type"], "city")
        self.assertFalse(location["precise_coordinates_stored"])
        data["provider_search"]["location"] = {"type": "city", "display_value": "", "precise_coordinates_stored": False}
        errors, _ = PROVIDER.validate_provider_options(data)
        self.assertTrue(any("display_value" in error for error in errors))
        with self.assertRaisesRegex(PROVIDER.ProviderDataError, "exact address is not required"):
            PROVIDER.build_search_query(["neurology"], "")

    def test_specialty_must_be_confirmed(self):
        data = self.data()
        data["provider_search"]["requested_specialties"] = []
        errors, _ = PROVIDER.validate_provider_options(data)
        self.assertTrue(any("requested_specialties" in error for error in errors))
        with self.assertRaisesRegex(PROVIDER.ProviderDataError, "specialty"):
            PROVIDER.build_search_query([], "Synthetic City")

    def test_unavailable_search_tools_have_a_non_fabrication_fallback(self):
        reference = (SKILL / "references" / "provider-search.md").read_text(encoding="utf-8")
        self.assertIn("does not currently provide live web or business search", reference)
        self.assertIn("do not fabricate listings", reference.lower())

    def test_provider_result_schema_requires_source_and_freshness_timestamp(self):
        for field in ("sources", "checked_at"):
            with self.subTest(field=field):
                data = self.data()
                del data["provider_search"]["results"][0][field]
                errors, _ = PROVIDER.validate_provider_options(data)
                self.assertTrue(any(field in error for error in errors))

    def test_provider_schema_rejects_invalid_verification(self):
        data = self.data()
        data["provider_search"]["results"][0]["verification_status"] = "guaranteed_best"
        errors, _ = PROVIDER.validate_provider_options(data)
        self.assertTrue(any("verification_status" in error for error in errors))

    def test_telephone_normalization_and_tel_link(self):
        normalized = PROVIDER.normalize_telephone("+351 000 000 123 ext. 45")
        self.assertEqual(normalized["international"], "+351000000123")
        self.assertEqual(normalized["call_uri"], "tel:+351000000123;ext=45")
        self.assertEqual(normalized["extension"], "45")

    def test_telephone_is_not_changed_when_country_is_uncertain(self):
        normalized = PROVIDER.normalize_telephone("000 000 123")
        self.assertIsNone(normalized["international"])
        self.assertIsNone(normalized["call_uri"])
        self.assertEqual(normalized["display"], "000 000 123")

    def test_duplicate_provider_sources_are_merged(self):
        first = self.provider()
        duplicate = copy.deepcopy(first)
        duplicate["id"] = "provider-synthetic-duplicate"
        duplicate["sources"] = [self.provider(1)["sources"][0]]
        merged = PROVIDER.merge_duplicate_providers([first, duplicate])
        self.assertEqual(len(merged), 1)
        self.assertEqual(len(merged[0]["sources"]), 3)

    def test_conflicting_telephone_uses_official_source_and_is_not_hidden(self):
        low_priority = self.provider()
        low_priority["sources"] = [self.provider(2)["sources"][0]]
        low_priority["telephone"]["display"] = "+351 000 000 099"
        low_priority["telephone"]["international"] = "+351000000099"
        low_priority["telephone"]["call_uri"] = "tel:+351000000099"
        low_priority["telephone"]["source_type"] = "business_or_maps_listing"
        official = self.provider()
        merged = PROVIDER.merge_duplicate_providers([low_priority, official])
        self.assertEqual(merged[0]["telephone"]["international"], "+351000000001")
        self.assertEqual(merged[0]["verification_status"], "conflicting_information")
        self.assertTrue(any("Conflicting telephone" in warning for warning in merged[0]["data_warnings"]))

    def test_conflicting_address_is_preserved_as_a_warning(self):
        first = self.provider()
        second = self.provider()
        second["address"]["display_address"] = "Different Synthetic Address"
        merged = PROVIDER.merge_duplicate_providers([first, second])
        self.assertEqual(merged[0]["verification_status"], "conflicting_information")
        self.assertTrue(any("Conflicting address" in warning for warning in merged[0]["data_warnings"]))

    def test_official_sources_are_prioritized(self):
        sources = [self.provider(2)["sources"][0], self.provider()["sources"][1], self.provider()["sources"][0]]
        ordered = sorted(sources, key=PROVIDER.source_priority, reverse=True)
        self.assertEqual(ordered[0]["source_type"], "official_registry")
        self.assertEqual(ordered[-1]["source_type"], "business_or_maps_listing")

    def test_ranking_is_transparent_and_uses_selected_preferences(self):
        ranked = PROVIDER.rank_providers(
            self.data()["provider_search"]["results"],
            ["Neurologia"],
            {"maximum_distance_km": 15, "languages": ["Português"], "insurance": "Plano de Teste"},
        )
        self.assertEqual(ranked[0]["id"], "provider-synthetic-001")
        self.assertGreater(len(ranked[0]["ranking_explanation"]), 2)
        self.assertIn("Listed specialty matches", " ".join(ranked[0]["ranking_explanation"]))

    def test_sponsored_result_is_labelled_and_sponsorship_does_not_add_score(self):
        organic = self.provider()
        sponsored = self.provider()
        sponsored["id"] = "provider-synthetic-sponsored"
        sponsored["provider_name"] = "Sponsored Synthetic Fixture"
        sponsored["sponsored"] = True
        sponsored["sponsorship_label"] = "Sponsored test listing"
        ranked = PROVIDER.rank_providers([sponsored, organic], ["Neurologia"], {})
        sponsored_result = next(value for value in ranked if value["sponsored"])
        organic_result = next(value for value in ranked if not value["sponsored"])
        self.assertEqual(sponsored_result["ranking_score"], organic_result["ranking_score"])
        self.assertIn("Sponsored placement", " ".join(sponsored_result["ranking_explanation"]))

    def test_review_score_is_not_used_as_the_sole_ranking_factor(self):
        weak = self.provider(2)
        weak["review_score"] = 5.0
        weak["review_count"] = 1
        strong = self.provider(0)
        strong["review_score"] = 1.0
        strong["review_count"] = 0
        ranked = PROVIDER.rank_providers([weak, strong], ["Neurologia"], {"languages": ["Português"]})
        self.assertEqual(ranked[0]["id"], strong["id"])

    def test_missing_phone_and_booking_link_remain_valid(self):
        data = self.data()
        result = data["provider_search"]["results"][2]
        self.assertIsNone(result["telephone"])
        self.assertIsNone(result["booking_url"])
        errors, _ = PROVIDER.validate_provider_options(data)
        self.assertEqual(errors, [])

    def test_distance_is_marked_approximate(self):
        data = self.data()
        self.assertTrue(data["provider_search"]["location"]["distance_is_approximate"])
        self.assertTrue(all(result["distance"]["estimated"] for result in data["provider_search"]["results"] if result.get("distance")))

    def test_location_stays_out_of_medical_history_by_default(self):
        medical_record = json.loads(HEADACHE.read_text(encoding="utf-8"))
        self.assertNotIn("provider_search", medical_record)
        self.assertNotIn("location", medical_record)

    def test_search_query_contains_no_report_or_medication_data(self):
        query = PROVIDER.build_search_query(["neurologist"], "Synthetic City", ["Portuguese", "within 15 km"])
        self.assertEqual(query, "neurologist Synthetic City Portuguese within 15 km")
        self.assertNotIn("headache", query.lower())
        self.assertNotIn("500 mg", query.lower())
        self.assertNotIn("paracetamol", query.lower())

    def test_emergency_guidance_precedes_provider_search(self):
        skill = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.assertLess(skill.index("Check the latest information for urgent warning signs"), skill.index("Optional nearby professional finder"))
        reference = (SKILL / "references" / "provider-search.md").read_text(encoding="utf-8")
        self.assertLess(reference.index("## Urgent exception"), reference.index("## Consent and minimum necessary location"))
        self.assertIn("alternative to immediate assessment", reference.lower())

    def test_no_best_doctor_guarantee_or_endorsement(self):
        reference = (SKILL / "references" / "provider-search.md").read_text(encoding="utf-8").lower()
        self.assertIn("never use “best doctor,”", reference)
        self.assertIn("does not endorse or certify", reference)
        self.assertNotIn("guaranteed to diagnose", reference)

    def test_provider_exports_include_actions_disclaimer_and_visible_phone(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "out"
            result = self.run_script("render_provider_options.py", str(PROVIDER_EXAMPLE), "--output-dir", str(output), "--pdf", "--docx")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            for name in ("nearby-provider-options.json", "nearby-provider-options.md", "nearby-provider-options.html", "nearby-provider-options.pdf", "nearby-provider-options.docx"):
                self.assertGreater((output / name).stat().st_size, 100)
            html_text = (output / "nearby-provider-options.html").read_text(encoding="utf-8")
            markdown = (output / "nearby-provider-options.md").read_text(encoding="utf-8")
            docx = self.docx_text(output / "nearby-provider-options.docx")
            for content in (html_text, markdown, docx):
                self.assertIn("+351 000 000 001", content)
                self.assertIn("certifica os profissionais", content)
            self.assertIn('href="tel:+351000000001"', html_text)
            self.assertIn('href="https://synthetic-neuro-one.example.invalid/book"', html_text)
            self.assertIn('href="https://maps.example.invalid/directions/synthetic-one"', html_text)

    def test_provider_key_content_is_consistent_across_formats(self):
        from pypdf import PdfReader

        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "out"
            result = self.run_script("render_provider_options.py", str(PROVIDER_EXAMPLE), "--output-dir", str(output), "--pdf", "--docx")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            contents = [
                (output / "nearby-provider-options.md").read_text(encoding="utf-8"),
                (output / "nearby-provider-options.html").read_text(encoding="utf-8"),
                self.docx_text(output / "nearby-provider-options.docx"),
                "\n".join(page.extract_text() or "" for page in PdfReader(output / "nearby-provider-options.pdf").pages),
            ]
            for value in ("Neurologia", "+351 000 000 001", "verified_across_multiple_sources", "Synthetic clinic website", "2026-07-14T10:30:00+01:00", "certifica os profissionais"):
                for content in contents:
                    self.assertIn(value, " ".join(content.split()))

    def test_multilingual_call_script_and_unicode_clinic_name_are_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "out"
            result = self.run_script("render_provider_options.py", str(PROVIDER_EXAMPLE), "--output-dir", str(output), "--docx")
            self.assertEqual(result.returncode, 0, result.stderr)
            phrase = self.data()["provider_search"]["call_script"]
            clinic = "Centro Neurológico Sintético Aurora"
            self.assertIn(phrase, (output / "nearby-provider-options.html").read_text(encoding="utf-8"))
            self.assertIn(clinic, self.docx_text(output / "nearby-provider-options.docx"))

    def test_right_to_left_result_rendering(self):
        data = self.data()
        data["provider_search"]["search_language"] = "ar"
        data["provider_search"]["call_script"] = "مرحبًا، أود حجز موعد مناسب."
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            source = base / "rtl.json"
            source.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            result = self.run_script("render_provider_options.py", str(source), "--output-dir", str(base / "out"))
            self.assertEqual(result.returncode, 0, result.stderr)
            html_text = (base / "out" / "nearby-provider-options.html").read_text(encoding="utf-8")
            self.assertIn('dir="rtl"', html_text)
            self.assertIn("مرحبًا", html_text)

    def test_provider_export_does_not_silently_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "out"
            first = self.run_script("render_provider_options.py", str(PROVIDER_EXAMPLE), "--output-dir", str(output))
            second = self.run_script("render_provider_options.py", str(PROVIDER_EXAMPLE), "--output-dir", str(output))
            self.assertEqual(first.returncode, 0, first.stderr)
            self.assertNotEqual(second.returncode, 0)
            self.assertIn("already exists", second.stderr)

    def test_fixture_contains_no_real_provider_data(self):
        fixture = PROVIDER_EXAMPLE.read_text(encoding="utf-8")
        self.assertGreaterEqual(fixture.count("SYNTHETIC TEST PROVIDER — NOT A REAL PROFESSIONAL OR CLINIC"), 3)
        for prohibited in ("@", "www.", "Hospital da Luz", "CUF", "SNS 24"):
            self.assertNotIn(prohibited, fixture)


if __name__ == "__main__":
    unittest.main()
