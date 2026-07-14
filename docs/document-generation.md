# Document Generation

## Canonical data

All formats are generated from one validated `structured-history.json`. Confirmed facts, dates, medication details, timeline, provenance, confirmation status, warning notes, questions, and image captions therefore share one source.

## PDF design

The PDF uses A4 pages, restrained navy and teal accents, standard sans-serif fonts, clear tables, sufficient margins, page numbers, and a status footer. It remains readable in black and white. The first page contains the title, patient confirmation status, clinician-review status, intended consultation, generation date, report language, disclaimer, reason, executive summary, functional impact, priorities, and only relevant warning or verification notes. Dynamic detail begins on later pages. Empty sections and generic anatomy illustrations are omitted.

## DOCX structure

The DOCX uses real Word headings, editable tables and captions, proportional inline images, intentional page breaks, standard fonts, headers, footers, and a page-number field. A final blank **Clinician Notes** section provides fields for observations, confirmed information, assessment, requested examinations, plan, follow-up, clinician details, and date without implying review.

## Versioning and overwrite protection

Default filenames contain no patient name. Rendering stops if any destination exists unless `--overwrite` is supplied. Users may instead choose a new output directory or create dated/versioned directories. This prevents accidental loss of prior reports.

## Dependencies

Install Python 3.10+ and:

```bash
python -m pip install -e ".[documents]"
```

The group installs `jsonschema`, `Pillow`, `python-docx`, `WeasyPrint`, and ReportLab. WeasyPrint is the HTML/CSS renderer on supported hosts. A structured ReportLab fallback is used when native WeasyPrint libraries are unavailable. Missing PDF or DOCX dependencies cause an explicit failure; the renderer never reports a file it did not create.
