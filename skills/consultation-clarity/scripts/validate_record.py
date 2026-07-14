#!/usr/bin/env python3
"""Validate a Consultation Clarity structured-history JSON record."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

ALLOWED_CONFIRMATION = {"confirmed_by_user", "partially_confirmed", "not_confirmed"}
ALLOWED_SOURCE_TYPES = {"patient_reported", "caregiver_reported", "patient_uploaded", "document_extracted", "clinician_confirmed", "ai_organized", "unknown"}
ALLOWED_VERIFICATION = {"verified_from_document", "confirmed_by_user", "reported_not_verified", "inferred_for_discussion", "not_reviewed", "unknown"}
ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
DEFAULT_SCHEMA = Path(__file__).resolve().parents[1] / "assets" / "structured-record.schema.json"


def _walk_evidence(value: Any, path: str, errors: list[str]) -> None:
    if isinstance(value, dict):
        if "source_type" in value and value["source_type"] not in ALLOWED_SOURCE_TYPES:
            errors.append(f"{path}/source_type: invalid source type")
        if "verification_status" in value and value["verification_status"] not in ALLOWED_VERIFICATION:
            errors.append(f"{path}/verification_status: invalid verification state")
        for key, child in value.items():
            _walk_evidence(child, f"{path}/{key}", errors)
    elif isinstance(value, list):
        for index, child in enumerate(value):
            _walk_evidence(child, f"{path}/{index}", errors)


def fallback_validate(data: Any) -> list[str]:
    errors: list[str] = []
    if not isinstance(data, dict):
        return ["<root>: must be a JSON object"]
    for key in ("schema_version", "meta", "chief_concern", "executive_summary", "provenance"):
        if key not in data:
            errors.append(f"<root>/{key}: required field is missing")
    if data.get("schema_version") != "0.1.0":
        errors.append("<root>/schema_version: must equal '0.1.0'")
    meta = data.get("meta")
    if not isinstance(meta, dict):
        errors.append("<root>/meta: must be an object")
    else:
        for key in ("interview_language", "report_language"):
            if not isinstance(meta.get(key), str) or len(meta.get(key, "")) < 2:
                errors.append(f"<root>/meta/{key}: must be a language string")
        if meta.get("confirmation_status") not in ALLOWED_CONFIRMATION:
            errors.append("<root>/meta/confirmation_status: invalid confirmation status")
        if meta.get("clinician_review_status") != "not_recorded":
            errors.append("<root>/meta/clinician_review_status: must equal 'not_recorded'")
    for key in ("chief_concern", "executive_summary"):
        if not isinstance(data.get(key), str) or not data.get(key, "").strip():
            errors.append(f"<root>/{key}: must be a non-empty string")
    if not isinstance(data.get("provenance"), list) or not data.get("provenance"):
        errors.append("<root>/provenance: must be a non-empty array")
    _walk_evidence(data, "<root>", errors)
    for index, item in enumerate(data.get("timeline", []) if isinstance(data.get("timeline"), list) else []):
        date_iso = item.get("date_iso") if isinstance(item, dict) else None
        if date_iso is not None and (not isinstance(date_iso, str) or not ISO_DATE_RE.fullmatch(date_iso)):
            errors.append(f"<root>/timeline/{index}/date_iso: must be YYYY-MM-DD or null")
    return errors


def validate_data(data: Any, schema_path: Path = DEFAULT_SCHEMA) -> tuple[list[str], str]:
    try:
        import jsonschema  # type: ignore
    except ImportError:
        return fallback_validate(data), "stdlib-fallback"
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    validator = jsonschema.Draft202012Validator(schema, format_checker=jsonschema.FormatChecker())
    errors = []
    for error in sorted(validator.iter_errors(data), key=lambda e: [str(p) for p in e.absolute_path]):
        path = "/".join(str(p) for p in error.absolute_path)
        errors.append(f"{path or '<root>'}: {error.message}")
    return errors, "jsonschema"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--schema", type=Path, default=DEFAULT_SCHEMA)
    args = parser.parse_args()
    try:
        data = json.loads(args.input.read_text(encoding="utf-8"))
        errors, engine = validate_data(data, args.schema)
    except Exception as exc:
        errors, engine = [f"Cannot validate JSON: {exc}"], "unavailable"
    print(json.dumps({"valid": not errors, "engine": engine, "errors": errors}, indent=2, ensure_ascii=False))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
