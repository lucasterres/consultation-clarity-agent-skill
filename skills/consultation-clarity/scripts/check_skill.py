#!/usr/bin/env python3
"""Validate Consultation Clarity and portable Agent Skills conventions."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
REQUIRED_REFERENCES = {
    "interview-workflow.md", "safety-and-boundaries.md", "red-flags.md",
    "multilingual-behavior.md", "provenance-model.md", "report-writing.md",
    "document-handling.md", "image-handling.md", "sources.md",
    "provider-search.md",
}
REQUIRED_ASSETS = {"report-template.html", "report-template.md", "report-style.css", "structured-record.schema.json", "provider-options.schema.json", "provider-style.css"}
REQUIRED_SCRIPTS = {"check_skill.py", "validate_record.py", "anonymize_record.py", "prepare_images.py", "render_report.py", "provider_finder.py", "render_provider_options.py"}
PLACEHOLDERS = ("YOUR-" + "USER", "YOUR-" + "USERNAME", "EXAMPLE-" + "OWNER", "TO" + "DO:", "T" + "BD")
DISCLAIMER_TERMS = ("not a diagnostic", "not a healthcare professional", "never diagnose", "never prescribe")


def parse_frontmatter(text: str) -> tuple[dict[str, str], str]:
    normalized = text.replace("\r\n", "\n")
    if not normalized.startswith("---\n"):
        raise ValueError("SKILL.md must begin with YAML frontmatter")
    end = normalized.find("\n---\n", 4)
    if end < 0:
        raise ValueError("SKILL.md frontmatter is not closed")
    data: dict[str, str] = {}
    for raw in normalized[4:end].splitlines():
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        if raw.startswith((" ", "\t")) or ":" not in raw:
            raise ValueError(f"Only flat name/description frontmatter is portable: {raw}")
        key, value = raw.split(":", 1)
        data[key.strip()] = value.strip().strip('"\'')
    return data, normalized[end + 5:]


def validate(skill_dir: Path) -> list[str]:
    errors: list[str] = []
    manifest = skill_dir / "SKILL.md"
    if not manifest.is_file():
        return ["Missing SKILL.md"]
    text = manifest.read_text(encoding="utf-8")
    try:
        metadata, body = parse_frontmatter(text)
    except ValueError as exc:
        return [str(exc)]
    extra = set(metadata) - {"name", "description"}
    if extra:
        errors.append("Non-portable SKILL.md frontmatter fields: " + ", ".join(sorted(extra)))
    name, description = metadata.get("name", ""), metadata.get("description", "")
    if not name or len(name) > 64 or not NAME_RE.fullmatch(name):
        errors.append("Frontmatter 'name' must be 1-64 lowercase letters, digits, or single hyphens")
    elif skill_dir.name != name:
        errors.append(f"Directory name '{skill_dir.name}' must match skill name '{name}'")
    if not description or len(description) > 1024:
        errors.append("Frontmatter 'description' must be 1-1024 characters")
    if len(text.splitlines()) > 500:
        errors.append("SKILL.md must remain at or below 500 lines")
    lower_body = body.lower()
    if not any(term in lower_body for term in DISCLAIMER_TERMS):
        errors.append("SKILL.md lacks required safety/disclaimer language")
    for folder, expected in (("references", REQUIRED_REFERENCES), ("assets", REQUIRED_ASSETS), ("scripts", REQUIRED_SCRIPTS)):
        existing = {p.name for p in (skill_dir / folder).iterdir()} if (skill_dir / folder).is_dir() else set()
        missing = expected - existing
        if missing:
            errors.append(f"Missing {folder}: {', '.join(sorted(missing))}")
    if not (skill_dir / "agents" / "openai.yaml").is_file():
        errors.append("Missing agents/openai.yaml")
    corpus = "\n".join(
        p.read_text(encoding="utf-8", errors="replace")
        for p in skill_dir.rglob("*")
        if p.is_file() and p.resolve() != Path(__file__).resolve() and p.suffix != ".pyc" and "__pycache__" not in p.parts
    )
    for placeholder in PLACEHOLDERS:
        if placeholder in corpus:
            errors.append(f"Unsupported placeholder text found: {placeholder}")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("skill_dir", type=Path)
    args = parser.parse_args()
    errors = validate(args.skill_dir)
    print(json.dumps({"valid": not errors, "errors": errors}, indent=2, ensure_ascii=False))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
