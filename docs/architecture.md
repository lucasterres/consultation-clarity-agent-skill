# Architecture

## Portable Agent Skill

The runtime lives in `skills/consultation-clarity/`. `SKILL.md` contains the short cross-client workflow; `references/` contains conditional detail; `assets/` contains the schema and report templates; `scripts/` provides deterministic local operations; and `agents/openai.yaml` supplies optional Codex UI metadata. The same folder can be installed in Claude Code or Codex skill locations.

## No required backend

The skill has no required server, account, analytics, telemetry, or network call. The host AI platform may still process prompts and files according to its own policies. Local scripts use only local files.

Live provider discovery is also host-driven. The skill inspects available web, business, maps, browser, registry, or location tools and asks for location consent where applicable. `provider_finder.py` and `render_provider_options.py` make no network requests; they process already collected public data deterministically.

## JSON source of truth

`structured-record.schema.json` defines metadata, clinical communication content, provenance, verification, documents, images, contradictions, and changes. `validate_record.py` uses JSON Schema when available and a conservative fallback otherwise. Rendering stops on invalid data.

Time-sensitive provider search uses a separate `provider-options.schema.json`. The medical schema permits only an optional pointer when the user explicitly requests linkage. Provider location and results are absent from the permanent medical history by default.

## Document pipeline

`render_report.py` produces Markdown and semantic HTML, then uses the same in-memory record for PDF and DOCX. WeasyPrint renders A4 PDF from HTML/CSS. `python-docx` creates real headings, tables, images, page breaks, headers, footers, page-number fields, and an editable clinician-notes section.

`render_provider_options.py` uses its own restrained card template to produce separately named Markdown, HTML, PDF, DOCX, and JSON files. HTML contains accessible text links for calls, websites, booking, and directions. PDF and DOCX keep the telephone number visible. The renderer preserves Unicode and uses right-to-left document direction in HTML when indicated.

## Provider result processing

`provider_finder.py` builds minimized search terms, normalizes telephone numbers conservatively, prioritizes official sources, merges clear duplicate listings, preserves telephone/address conflicts, and orders results using explained practical preferences. Review scores are not used as a clinical-quality measure, and sponsorship adds no ranking weight.

## Image pipeline

`prepare_images.py` uses Pillow to correct EXIF orientation, preserve proportions, resize, convert to RGB, compress, and save report copies without EXIF metadata. It does not crop or modify originals. Privacy metadata remains explicit in the JSON.

## Compatibility

Claude Code discovers personal skills under `~/.claude/skills` and project skills under `.claude/skills`. Codex discovers personal skills under `~/.agents/skills` and project skills under `.agents/skills`. Detailed client-specific extensions are deliberately excluded from the portable `SKILL.md` frontmatter.
