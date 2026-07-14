# Architecture

## Portable Agent Skill

The runtime lives in `skills/consultation-clarity/`. `SKILL.md` contains the short cross-client workflow; `references/` contains conditional detail; `assets/` contains the schema and report templates; `scripts/` provides deterministic local operations; and `agents/openai.yaml` supplies optional Codex UI metadata. The same folder can be installed in Claude Code or Codex skill locations.

## No required backend

The skill has no required server, account, analytics, telemetry, or network call. The host AI platform may still process prompts and files according to its own policies. Local scripts use only local files.

## JSON source of truth

`structured-record.schema.json` defines metadata, clinical communication content, provenance, verification, documents, images, contradictions, and changes. `validate_record.py` uses JSON Schema when available and a conservative fallback otherwise. Rendering stops on invalid data.

## Document pipeline

`render_report.py` produces Markdown and semantic HTML, then uses the same in-memory record for PDF and DOCX. WeasyPrint renders A4 PDF from HTML/CSS. `python-docx` creates real headings, tables, images, page breaks, headers, footers, page-number fields, and an editable clinician-notes section.

## Image pipeline

`prepare_images.py` uses Pillow to correct EXIF orientation, preserve proportions, resize, convert to RGB, compress, and save report copies without EXIF metadata. It does not crop or modify originals. Privacy metadata remains explicit in the JSON.

## Compatibility

Claude Code discovers personal skills under `~/.claude/skills` and project skills under `.claude/skills`. Codex discovers personal skills under `~/.agents/skills` and project skills under `.agents/skills`. Detailed client-specific extensions are deliberately excluded from the portable `SKILL.md` frontmatter.
