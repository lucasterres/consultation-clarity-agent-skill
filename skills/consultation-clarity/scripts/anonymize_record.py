#!/usr/bin/env python3
"""Remove common direct identifiers. Manual review is still required."""
from __future__ import annotations
import argparse, json, re
from pathlib import Path
from typing import Any

IDENTIFIER_KEYS = {"name", "full_name", "first_name", "last_name", "address", "street_address", "postal_address", "phone", "telephone", "mobile", "email", "national_id", "patient_id", "medical_record_number", "insurance_number", "tax_number", "passport_number", "social_security_number", "date_of_birth"}
EMAIL_RE = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.I)
PHONE_RE = re.compile(r"(?<!\w)(?:\+?\d[\d ()-]{7,}\d)(?!\w)")
URL_RE = re.compile(r"https?://\S+", re.I)
LABELED_ID_RE = re.compile(r"\b(?:MRN|medical record|patient ID|national ID|insurance number)\s*[:#-]?\s*[A-Z0-9][A-Z0-9-]{3,}\b", re.I)


def redact_text(text: str) -> str:
    return LABELED_ID_RE.sub("[REDACTED IDENTIFIER]", URL_RE.sub("[REDACTED URL]", PHONE_RE.sub("[REDACTED PHONE]", EMAIL_RE.sub("[REDACTED EMAIL]", text))))


def anonymize(value: Any, removed: list[str], path: str = "") -> Any:
    if isinstance(value, dict):
        result: dict[str, Any] = {}
        for key, child in value.items():
            child_path = f"{path}.{key}" if path else key
            if key.lower() in IDENTIFIER_KEYS:
                removed.append(child_path)
                continue
            result[key] = anonymize(child, removed, child_path)
        return result
    if isinstance(value, list):
        return [anonymize(item, removed, f"{path}[{i}]") for i, item in enumerate(value)]
    if isinstance(value, str):
        return redact_text(value)
    return value


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    try:
        if args.output.exists() and not args.overwrite:
            raise FileExistsError(f"Output exists: {args.output}. Use --overwrite to replace it.")
        data = json.loads(args.input.read_text(encoding="utf-8"))
        removed: list[str] = []
        cleaned = anonymize(data, removed)
        if isinstance(cleaned, dict):
            cleaned.setdefault("meta", {})
            if isinstance(cleaned["meta"], dict):
                cleaned["meta"]["direct_identifiers_included"] = False
                cleaned["meta"]["anonymization_notice"] = "Automated anonymization applied; manual review is still required. The output is not guaranteed anonymous."
            cleaned["anonymization_log"] = {"removed_fields": removed, "guaranteed_anonymous": False}
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(cleaned, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    except (OSError, json.JSONDecodeError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, indent=2, ensure_ascii=False))
        return 1
    print(json.dumps({"output": str(args.output), "removed_fields": removed}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
