#!/usr/bin/env python3
"""Deterministic provider-result utilities; this module never performs network access."""
from __future__ import annotations

import argparse
import copy
import json
import re
import sys
import unicodedata
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable

DEFAULT_SCHEMA = Path(__file__).resolve().parents[1] / "assets" / "provider-options.schema.json"
PROVIDER_DISCLAIMER = (
    "Consultation Clarity does not endorse or certify the professionals listed. "
    "Results are based on publicly available information and the preferences selected "
    "by the user. Information may change and should be confirmed directly with the provider."
)
SOURCE_PRIORITY = {
    "official_registry": 100,
    "official_health_service": 95,
    "official_clinic_or_hospital": 90,
    "official_insurer": 85,
    "professional_association": 80,
    "healthcare_appointment_platform": 55,
    "business_or_maps_listing": 45,
    "other_public_source": 20,
}
VERIFICATION_VALUES = {
    "verified_on_official_site",
    "verified_in_professional_registry",
    "verified_across_multiple_sources",
    "business_listing_only",
    "conflicting_information",
    "not_fully_verified",
}
PHONE_EXT_RE = re.compile(r"(?:ext\.?|extension|x)\s*([0-9]+)\s*$", re.IGNORECASE)


class ProviderDataError(ValueError):
    """Raised when provider data cannot be handled safely."""


def canonical(value: Any) -> str:
    text = unicodedata.normalize("NFKD", str(value or "")).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def build_search_query(
    specialties: Iterable[str],
    location: str,
    preferences: Iterable[str] | None = None,
) -> str:
    """Build a minimal query containing no clinical record content."""
    clean_specialties = [" ".join(str(value).split()) for value in specialties if str(value).strip()]
    clean_location = " ".join(str(location).split())
    clean_preferences = [" ".join(str(value).split()) for value in preferences or [] if str(value).strip()]
    if not clean_specialties:
        raise ProviderDataError("Confirm at least one specialty before searching")
    if not clean_location:
        raise ProviderDataError("An approximate location is required; an exact address is not required")
    return " ".join([*clean_specialties, clean_location, *clean_preferences])


def normalize_telephone(display: str, country_code: str | None = None) -> dict[str, str | None]:
    """Preserve display text and add an international form only when unambiguous."""
    original = " ".join(str(display or "").split())
    if not original:
        raise ProviderDataError("Telephone display value cannot be empty")
    extension_match = PHONE_EXT_RE.search(original)
    extension = extension_match.group(1) if extension_match else None
    base = original[: extension_match.start()] if extension_match else original
    has_plus = base.lstrip().startswith("+")
    digits = re.sub(r"\D", "", base)
    normalized: str | None = None
    if has_plus and 6 <= len(digits) <= 15:
        normalized = "+" + digits
    elif country_code:
        code_digits = re.sub(r"\D", "", country_code)
        local_digits = digits.lstrip("0")
        if country_code.strip().startswith("+") and code_digits and local_digits and len(code_digits + local_digits) <= 15:
            normalized = "+" + code_digits + local_digits
    call_uri = f"tel:{normalized}" if normalized else None
    if call_uri and extension:
        call_uri += f";ext={extension}"
    return {"display": original, "international": normalized, "call_uri": call_uri, "extension": extension}


def source_priority(source: dict[str, Any]) -> int:
    return SOURCE_PRIORITY.get(str(source.get("source_type", "")), 0)


def _source_identity(source: dict[str, Any]) -> tuple[str, str]:
    return canonical(source.get("source_name")), str(source.get("source_url", "")).rstrip("/")


def _best_source(provider: dict[str, Any]) -> dict[str, Any] | None:
    sources = provider.get("sources") or []
    return max(sources, key=source_priority, default=None)


def _provider_identity(provider: dict[str, Any]) -> tuple[str, str]:
    return canonical(provider.get("provider_name") or provider.get("clinic_name")), canonical(provider.get("clinic_name"))


def _add_warning(provider: dict[str, Any], warning: str) -> None:
    warnings = provider.setdefault("data_warnings", [])
    if warning not in warnings:
        warnings.append(warning)


def _merge_sources(target: dict[str, Any], incoming: dict[str, Any]) -> None:
    existing = {_source_identity(source) for source in target.setdefault("sources", [])}
    for source in incoming.get("sources") or []:
        if _source_identity(source) not in existing:
            target["sources"].append(copy.deepcopy(source))
            existing.add(_source_identity(source))
    target["sources"].sort(key=source_priority, reverse=True)


def _contact_priority(provider: dict[str, Any], field: str) -> int:
    value = provider.get(field)
    if isinstance(value, dict) and value.get("source_type"):
        return SOURCE_PRIORITY.get(str(value["source_type"]), 0)
    best = _best_source(provider)
    return source_priority(best) if best else 0


def merge_duplicate_providers(providers: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    """Merge clear same-provider/same-clinic duplicates and preserve conflicts."""
    merged: list[dict[str, Any]] = []
    by_identity: dict[tuple[str, str], dict[str, Any]] = {}
    for raw in providers:
        item = copy.deepcopy(raw)
        identity = _provider_identity(item)
        if not any(identity):
            merged.append(item)
            continue
        target = by_identity.get(identity)
        if target is None:
            item.setdefault("data_warnings", [])
            by_identity[identity] = item
            merged.append(item)
            continue
        old_phone = (target.get("telephone") or {}).get("international") or (target.get("telephone") or {}).get("display")
        new_phone = (item.get("telephone") or {}).get("international") or (item.get("telephone") or {}).get("display")
        if old_phone and new_phone and canonical(old_phone) != canonical(new_phone):
            _add_warning(target, f"Conflicting telephone information: {old_phone} / {new_phone}. Confirm on the official site before calling.")
            target["verification_status"] = "conflicting_information"
            if _contact_priority(item, "telephone") > _contact_priority(target, "telephone"):
                target["telephone"] = copy.deepcopy(item["telephone"])
        elif not old_phone and new_phone:
            target["telephone"] = copy.deepcopy(item["telephone"])
        old_address = (target.get("address") or {}).get("display_address")
        new_address = (item.get("address") or {}).get("display_address")
        if old_address and new_address and canonical(old_address) != canonical(new_address):
            _add_warning(target, f"Conflicting address information: {old_address} / {new_address}. Confirm before travelling.")
            target["verification_status"] = "conflicting_information"
            if _contact_priority(item, "address") > _contact_priority(target, "address"):
                target["address"] = copy.deepcopy(item["address"])
        elif not old_address and new_address:
            target["address"] = copy.deepcopy(item["address"])
        for field in ("website", "booking_url", "directions_url"):
            if not target.get(field) and item.get(field):
                target[field] = item[field]
        for field in ("languages", "insurance", "accessibility", "opening_hours", "match_reasons"):
            values = list(target.get(field) or [])
            for value in item.get(field) or []:
                if value not in values:
                    values.append(value)
            target[field] = values
        for warning in item.get("data_warnings") or []:
            _add_warning(target, warning)
        _merge_sources(target, item)
    return merged


def _matches(values: Iterable[str], requested: Iterable[str]) -> bool:
    available = {canonical(value) for value in values}
    return any(canonical(value) in available for value in requested)


def rank_providers(
    providers: Iterable[dict[str, Any]],
    requested_specialties: Iterable[str],
    preferences: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Rank practical fit transparently; this is not a clinical-quality score."""
    prefs = preferences or {}
    specialty_terms = [canonical(value) for value in requested_specialties]
    ranked: list[dict[str, Any]] = []
    for raw in providers:
        item = copy.deepcopy(raw)
        score = 0
        reasons: list[str] = []
        specialty = canonical(item.get("specialty"))
        if any(term and (term in specialty or specialty in term) for term in specialty_terms):
            score += 50
            reasons.append("Listed specialty matches the requested consultation")
        registration = (item.get("registration") or {}).get("status")
        if registration == "verified_in_professional_registry":
            score += 25
            reasons.append("Professional registration was verified in a listed registry")
        best_source = _best_source(item)
        if best_source and source_priority(best_source) >= 80:
            score += 8
            reasons.append("Core information is supported by an official or professional source")
        distance = item.get("distance") or {}
        maximum = prefs.get("maximum_distance_km")
        if distance.get("unit") == "km" and isinstance(distance.get("value"), (int, float)):
            if maximum is None or distance["value"] <= maximum:
                score += max(2, 15 - min(int(distance["value"]), 13))
                reasons.append("Location is within the selected distance preference")
        if prefs.get("languages") and _matches(item.get("languages") or [], prefs["languages"]):
            score += 10
            reasons.append("A listed language matches the selected preference")
        if prefs.get("insurance") and canonical(prefs["insurance"]) in {canonical(v) for v in item.get("insurance") or []}:
            score += 10
            reasons.append("The selected insurance is listed; coverage still needs confirmation")
        if prefs.get("accessibility") and _matches(item.get("accessibility") or [], prefs["accessibility"]):
            score += 6
            reasons.append("A listed accessibility feature matches the selected preference")
        if item.get("booking_url"):
            score += 3
            reasons.append("A public booking link was available when checked")
        review_count = item.get("review_count")
        if isinstance(review_count, int) and review_count >= 20:
            score += 1
            reasons.append("Review volume was used only as a secondary discovery signal, not proof of clinical quality")
        if item.get("sponsored"):
            reasons.append("Sponsored placement; sponsorship did not improve ranking")
        item["ranking_score"] = score
        item["ranking_explanation"] = reasons
        item["match_reasons"] = list(dict.fromkeys([*(item.get("match_reasons") or []), *reasons]))
        ranked.append(item)
    return sorted(
        ranked,
        key=lambda value: (
            -int(value.get("ranking_score", 0)),
            bool(value.get("sponsored", False)),
            float((value.get("distance") or {}).get("value", float("inf"))),
            canonical(value.get("provider_name") or value.get("clinic_name")),
        ),
    )


def fallback_validate(data: Any) -> list[str]:
    errors: list[str] = []
    if not isinstance(data, dict):
        return ["<root>: must be a JSON object"]
    if data.get("schema_version") != "0.2.0":
        errors.append("<root>/schema_version: must equal '0.2.0'")
    search = data.get("provider_search")
    if not isinstance(search, dict):
        return [*errors, "<root>/provider_search: required object is missing"]
    if search.get("requested") is not True or search.get("consent_to_search") is not True:
        errors.append("<root>/provider_search: requested and consent_to_search must both be true")
    if not search.get("requested_specialties"):
        errors.append("<root>/provider_search/requested_specialties: confirm at least one specialty")
    location = search.get("location")
    if not isinstance(location, dict) or not location.get("display_value"):
        errors.append("<root>/provider_search/location: an approximate location is required")
    elif location.get("precise_coordinates_stored") is not False:
        errors.append("<root>/provider_search/location/precise_coordinates_stored: must be false")
    try:
        datetime.fromisoformat(str(search.get("searched_at", "")).replace("Z", "+00:00"))
    except ValueError:
        errors.append("<root>/provider_search/searched_at: must be an ISO date-time")
    for index, result in enumerate(search.get("results") or []):
        path = f"<root>/provider_search/results/{index}"
        if result.get("verification_status") not in VERIFICATION_VALUES:
            errors.append(path + "/verification_status: invalid value")
        if not result.get("sources"):
            errors.append(path + "/sources: at least one source is required")
        if not result.get("checked_at"):
            errors.append(path + "/checked_at: timestamp is required")
    return errors


def validate_provider_options(data: Any, schema_path: Path = DEFAULT_SCHEMA) -> tuple[list[str], str]:
    try:
        import jsonschema  # type: ignore
    except ImportError:
        return fallback_validate(data), "stdlib-fallback"
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    validator = jsonschema.Draft202012Validator(schema, format_checker=jsonschema.FormatChecker())
    errors = []
    for error in sorted(validator.iter_errors(data), key=lambda item: [str(part) for part in item.absolute_path]):
        path = "/".join(str(part) for part in error.absolute_path)
        errors.append(f"{path or '<root>'}: {error.message}")
    return errors, "jsonschema"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    validate_parser = subparsers.add_parser("validate", help="Validate a provider-options JSON file")
    validate_parser.add_argument("input", type=Path)
    process_parser = subparsers.add_parser("process", help="Merge duplicates and apply transparent practical-fit ranking")
    process_parser.add_argument("input", type=Path)
    process_parser.add_argument("--output", type=Path, required=True)
    process_parser.add_argument("--overwrite", action="store_true")
    phone_parser = subparsers.add_parser("normalize-phone", help="Normalize a public telephone number conservatively")
    phone_parser.add_argument("telephone")
    phone_parser.add_argument("--country-code")
    args = parser.parse_args()
    try:
        if args.command in {"validate", "process"}:
            data = json.loads(args.input.read_text(encoding="utf-8"))
            errors, engine = validate_provider_options(data)
            if args.command == "validate":
                print(json.dumps({"valid": not errors, "engine": engine, "errors": errors}, indent=2, ensure_ascii=False))
                return 0 if not errors else 1
            if errors:
                raise ProviderDataError("Provider options validation failed:\n- " + "\n- ".join(errors))
            if args.output.exists() and not args.overwrite:
                raise ProviderDataError(f"Output file already exists; use --overwrite or a new path: {args.output}")
            search = data["provider_search"]
            merged = merge_duplicate_providers(search["results"])
            search["results"] = rank_providers(merged, search["requested_specialties"], search["preferences"])
            final_errors, _ = validate_provider_options(data)
            if final_errors:
                raise ProviderDataError("Processed provider options are invalid:\n- " + "\n- ".join(final_errors))
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            print(json.dumps({"ok": True, "validation_engine": engine, "results": len(search["results"]), "output": str(args.output)}, indent=2, ensure_ascii=False))
            return 0
        value = normalize_telephone(args.telephone, args.country_code)
        print(json.dumps(value, indent=2, ensure_ascii=False))
        return 0
    except (OSError, json.JSONDecodeError, ProviderDataError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, indent=2, ensure_ascii=False), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
