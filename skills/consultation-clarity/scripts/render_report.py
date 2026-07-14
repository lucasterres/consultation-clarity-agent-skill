#!/usr/bin/env python3
"""Validate and render one structured history to Markdown, HTML, PDF, and DOCX."""
from __future__ import annotations

import argparse
import html
import json
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
from prepare_images import prepare_image  # noqa: E402
from validate_record import DEFAULT_SCHEMA, validate_data  # noqa: E402

TITLE = "Patient Consultation Brief"
DISCLAIMER = (
    "This AI-assisted consultation brief organizes patient-provided information and listed documents. "
    "It is not a diagnosis, prescription, clinical validation, or emergency assessment. "
    "A qualified healthcare professional should confirm information requiring clinical assessment."
)
MEDICATION_NOTE = "Medication details are recorded as reported and are not treatment recommendations."
STATUS_LABELS = {
    "confirmed_by_user": "Confirmed by the patient",
    "partially_confirmed": "Partially confirmed",
    "not_confirmed": "Not yet confirmed",
}
RTL_PREFIXES = ("ar", "fa", "he", "ur", "ps", "sd", "yi")


class RenderError(RuntimeError):
    """A user-facing rendering error."""


def text(value: Any, default: str = "Not provided") -> str:
    return default if value is None or value == "" else str(value)


def statement(value: Any) -> str:
    return text(value.get("statement")) if isinstance(value, dict) else text(value)


def present(values: Any) -> bool:
    return isinstance(values, list) and bool(values)


def report_language(record: dict[str, Any]) -> str:
    meta = record.get("meta", {})
    return text(meta.get("report_language") or meta.get("language"), "en")


def is_rtl(language: str) -> bool:
    return language.lower().replace("_", "-").startswith(RTL_PREFIXES)


def status_label(record: dict[str, Any]) -> str:
    return STATUS_LABELS.get(record.get("meta", {}).get("confirmation_status"), "Not yet confirmed")


def clinician_review_label(record: dict[str, Any]) -> str:
    return "Clinician review not recorded"


def generated_date(record: dict[str, Any]) -> str:
    value = record.get("meta", {}).get("generated_at")
    return text(value, datetime.now(timezone.utc).isoformat(timespec="seconds"))


def escape_md(value: Any) -> str:
    return text(value).replace("|", "\\|").replace("\n", " ")


def md_list(values: Iterable[Any]) -> str:
    items = list(values)
    return "\n".join(f"- {statement(item)}" for item in items)


def md_table(headers: list[str], rows: list[list[Any]]) -> str:
    return "\n".join([
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
        *("| " + " | ".join(escape_md(cell) for cell in row) + " |" for row in rows),
    ])


def html_list(values: Iterable[Any]) -> str:
    return "<ul>" + "".join(f"<li>{html.escape(statement(item))}</li>" for item in values) + "</ul>"


def html_table(headers: list[str], rows: list[list[Any]], css_class: str = "") -> str:
    head = "".join(f"<th>{html.escape(header)}</th>" for header in headers)
    body = "".join("<tr>" + "".join(f"<td>{html.escape(text(cell))}</td>" for cell in row) + "</tr>" for row in rows)
    return f'<table class="{css_class}"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>'


def episode_rows(record: dict[str, Any]) -> list[list[Any]]:
    episode = record.get("current_episode")
    if not isinstance(episode, dict):
        return []
    labels = (("Onset", "onset"), ("Progression", "progression"), ("Location", "location"),
              ("Description", "description"), ("Frequency", "frequency"), ("Duration", "duration"),
              ("Associated symptoms", "associated_symptoms"), ("Current status", "current_status"))
    return [[label, episode[key]] for label, key in labels if episode.get(key)]


def timeline_rows(record: dict[str, Any]) -> list[list[Any]]:
    return [[item.get("date_display"), item.get("event"), item.get("source_type"), item.get("verification_status")]
            for item in record.get("timeline", []) if isinstance(item, dict)]


def medication_rows(record: dict[str, Any]) -> list[list[Any]]:
    rows = []
    for item in record.get("medications", []):
        if isinstance(item, dict):
            strength = item.get("strength_as_reported") or item.get("strength")
            rows.append([item.get("name"), strength, item.get("reported_use"), item.get("reported_effect"),
                         item.get("reported_adverse_effects"), item.get("verification_status")])
    return rows


def evidence_rows(values: Any) -> list[list[Any]]:
    return [[item.get("statement"), item.get("source_type"), item.get("verification_status"), item.get("source_reference")]
            for item in values or [] if isinstance(item, dict)]


def warning_blocks(record: dict[str, Any]) -> list[tuple[str, list[str]]]:
    warning = record.get("warning_signs")
    if not isinstance(warning, dict):
        return []
    blocks = []
    for label, key in (("Warning signs reported", "reported"), ("Warning signs explicitly denied", "explicitly_denied"), ("Information not assessed", "not_assessed")):
        if present(warning.get(key)):
            blocks.append((label, warning[key]))
    if warning.get("action_taken"):
        blocks.append(("Action recorded", [warning["action_taken"]]))
    return blocks


def important_notes(record: dict[str, Any]) -> list[str]:
    warning = record.get("warning_signs") if isinstance(record.get("warning_signs"), dict) else {}
    notes = [f"Warning sign reported: {item}" for item in warning.get("reported", [])]
    notes.extend(f"Requires clarification: {contradiction_text(item)}" for item in record.get("contradictions_to_confirm", [])[:2])
    notes.extend(f"Unverified: {statement(item)}" for item in record.get("unverified_information", [])[:2])
    return notes


def contradiction_text(item: Any) -> str:
    if isinstance(item, str):
        return item
    if not isinstance(item, dict):
        return text(item)
    versions = [statement(v) for v in item.get("statements", [])]
    resolution = item.get("resolution_note") or item.get("resolution_status", "unresolved")
    return " / ".join(versions) + f" — {resolution}"


def sorted_images(record: dict[str, Any]) -> list[dict[str, Any]]:
    items = [item for item in record.get("images", []) if isinstance(item, dict) and item.get("include_in_report")]
    return sorted(items, key=lambda item: (item.get("captured_date") is None, item.get("captured_date") or "", item.get("id", "")))


def image_caption(item: dict[str, Any], number: int) -> str:
    date = item.get("captured_date_display") or item.get("captured_date") or "Date unknown"
    if item.get("captured_date_approximate") and item.get("captured_date"):
        date = f"approximately {date}"
    subject = item.get("subject") or item.get("body_region") or "patient-provided photograph"
    if item.get("side") and item.get("side").lower() not in str(subject).lower():
        subject = f"{item['side']} {subject}"
    description = item.get("patient_description") or "No description supplied."
    visible = "; ".join(item.get("visible_features", []))
    features = f" Visible features recorded cautiously: {visible}." if visible else ""
    identifiers = item.get("privacy_review", {}).get("possible_identifiers", [])
    privacy = f" Possible identifiers requiring review: {'; '.join(identifiers)}." if identifiers else ""
    return (f"Image {number} — {subject}, {date}. {description}{features} "
            f"Source: patient-uploaded photograph. Verification: {item.get('verification_status', 'unknown')}.{privacy} Not clinically interpreted.")


def resolve_images(record: dict[str, Any], input_path: Path, output_dir: Path, max_width: int, quality: int, overwrite: bool) -> list[tuple[dict[str, Any], Path, str]]:
    resolved = []
    prepared_dir = output_dir / "report-images"
    for number, item in enumerate(sorted_images(record), 1):
        raw = Path(text(item.get("file_path"), ""))
        source = raw if raw.is_absolute() else (input_path.parent / raw)
        if not source.is_file():
            raise RenderError(f"Image file not found for {item.get('id', number)}: {source}")
        try:
            prepared = prepare_image(source, prepared_dir, number, max_width, quality, overwrite)
        except (OSError, ValueError, RuntimeError) as exc:
            raise RenderError(str(exc)) from exc
        resolved.append((item, Path(prepared["output"]), image_caption(item, number)))
    return resolved


def markdown_sections(record: dict[str, Any], images: list[tuple[dict[str, Any], Path, str]]) -> list[str]:
    sections: list[str] = []
    rows = episode_rows(record)
    if rows: sections.append("## Current episode\n\n" + md_table(["Field", "Reported information"], rows))
    rows = timeline_rows(record)
    if rows: sections.append("## Chronological timeline\n\n" + md_table(["Date", "Event", "Source", "Verification"], rows))
    symptoms = [item.get("description") if isinstance(item, dict) else item for item in record.get("symptoms", [])]
    for heading, values in (("Current symptoms", symptoms), ("Functional impact", record.get("functional_impact", [])),
                            ("Reported triggers and aggravating factors", record.get("triggers", [])),
                            ("Reported relieving factors", record.get("relieving_factors", []))):
        if present(values): sections.append(f"## {heading}\n\n" + md_list(values))
    rows = medication_rows(record)
    if rows: sections.append("## Medications and reported responses\n\n" + md_table(["Medication", "Strength as reported", "Reported use", "Reported response", "Reported adverse effects", "Verification"], rows) + f"\n\n*{MEDICATION_NOTE}*")
    for heading, key in (("Previous tests and consultations", "tests_and_consultations"), ("Clinician-confirmed information", "clinician_confirmed_information"), ("Relevant medical background", "relevant_background")):
        rows = evidence_rows(record.get(key))
        if rows: sections.append(f"## {heading}\n\n" + md_table(["Statement", "Source", "Verification", "Reference"], rows))
    for heading, values in warning_blocks(record):
        sections.append(f"## {heading}\n\n" + md_list(values))
    contradictions = [contradiction_text(item) for item in record.get("contradictions_to_confirm", [])]
    for heading, values in (("Contradictions requiring clarification", contradictions), ("Unverified information", record.get("unverified_information", [])), ("Missing information", record.get("missing_information", [])), ("Items worth taking", record.get("items_to_bring", []))):
        if present(values): sections.append(f"## {heading}\n\n" + md_list(values))
    if images:
        body = []
        for _, path, caption in images:
            body.extend([f"![{escape_md(caption)}](report-images/{path.name})", f"*{caption}*"])
        sections.append("## Patient-Provided Photographs\n\n" + "\n\n".join(body))
    rows = evidence_rows(record.get("provenance"))
    if rows: sections.append("## Provenance\n\n" + md_table(["Statement", "Source", "Verification", "Reference"], rows))
    return sections


def render_markdown(record: dict[str, Any], images: list[tuple[dict[str, Any], Path, str]]) -> str:
    meta = record["meta"]
    priorities = record.get("patient_priorities") or ([record["patient_goal"]] if record.get("patient_goal") else [])
    first = [
        f"# {TITLE}",
        f"**Document status:** {status_label(record)}  \n**Clinical review:** {clinician_review_label(record)}  \n**Intended consultation:** {text(meta.get('intended_specialty') or meta.get('intended_clinician'))}  \n**Generated:** {generated_date(record)}  \n**Report language:** {report_language(record)}",
        f"> {DISCLAIMER}",
        "## Reason for consultation\n\n" + record["chief_concern"],
        "## Executive summary\n\n" + record["executive_summary"],
    ]
    if present(record.get("functional_impact")): first.append("## Current functional impact\n\n" + md_list(record["functional_impact"]))
    if priorities: first.append("## Main patient priorities\n\n" + md_list(priorities))
    notes = important_notes(record)
    if notes: first.append("## Important verification notes\n\n" + md_list(notes))
    questions = record.get("questions_for_clinician", [])
    body = markdown_sections(record, images)
    if present(questions): body.append("## Questions for the clinician\n\n" + md_list(questions))
    body.append("---\n\n" + DISCLAIMER)
    return "\n\n".join(first + body).strip() + "\n"


def render_html(record: dict[str, Any], css: str, images: list[tuple[dict[str, Any], Path, str]]) -> str:
    meta = record["meta"]
    language = report_language(record)
    direction = "rtl" if is_rtl(language) else "ltr"
    priorities = record.get("patient_priorities") or ([record["patient_goal"]] if record.get("patient_goal") else [])
    first_bits = [
        f'<header><div class="eyebrow">AI-assisted consultation brief</div><h1>{TITLE}</h1></header>',
        '<div class="status-grid">' + "".join(
            f'<div><span>{html.escape(label)}</span><strong>{html.escape(text(value))}</strong></div>' for label, value in (
                ("Document status", status_label(record)), ("Clinical review", clinician_review_label(record)),
                ("Intended consultation", meta.get("intended_specialty") or meta.get("intended_clinician")),
                ("Generated", generated_date(record)), ("Report language", language))) + "</div>",
        f'<div class="notice">{html.escape(DISCLAIMER)}</div>',
        f'<section><h2>Reason for consultation</h2><p class="lead">{html.escape(record["chief_concern"])}</p></section>',
        f'<section><h2>Executive summary</h2><div class="summary">{html.escape(record["executive_summary"])}</div></section>',
    ]
    if present(record.get("functional_impact")): first_bits.append("<section><h2>Current functional impact</h2>" + html_list(record["functional_impact"]) + "</section>")
    if priorities: first_bits.append("<section><h2>Main patient priorities</h2>" + html_list(priorities) + "</section>")
    notes = important_notes(record)
    if notes: first_bits.append('<section class="note-card warning"><h2>Important warning or verification notes</h2>' + html_list(notes) + "</section>")

    detail: list[str] = []
    rows = episode_rows(record)
    if rows: detail.append("<section><h2>Current episode</h2>" + html_table(["Field", "Reported information"], rows) + "</section>")
    rows = timeline_rows(record)
    if rows: detail.append("<section><h2>Chronological timeline</h2>" + html_table(["Date", "Event", "Source", "Verification"], rows) + "</section>")
    symptoms = [item.get("description") if isinstance(item, dict) else item for item in record.get("symptoms", [])]
    for heading, values in (("Current symptoms", symptoms), ("Reported triggers and aggravating factors", record.get("triggers", [])), ("Reported relieving factors", record.get("relieving_factors", []))):
        if present(values): detail.append(f"<section><h2>{heading}</h2>{html_list(values)}</section>")
    rows = medication_rows(record)
    if rows: detail.append("<section><h2>Medications and reported responses</h2>" + html_table(["Medication", "Strength as reported", "Reported use", "Reported response", "Reported adverse effects", "Verification"], rows, "compact") + f"<p class=\"caption\">{MEDICATION_NOTE}</p></section>")
    for heading, key in (("Previous tests and consultations", "tests_and_consultations"), ("Clinician-confirmed information", "clinician_confirmed_information"), ("Relevant medical background", "relevant_background")):
        rows = evidence_rows(record.get(key))
        if rows: detail.append(f"<section><h2>{heading}</h2>" + html_table(["Statement", "Source", "Verification", "Reference"], rows) + "</section>")
    for heading, values in warning_blocks(record):
        kind = " warning" if heading == "Warning signs reported" else ""
        detail.append(f'<section class="note-card{kind}"><h2>{heading}</h2>{html_list(values)}</section>')
    contradictions = [contradiction_text(item) for item in record.get("contradictions_to_confirm", [])]
    for heading, values in (("Contradictions requiring clarification", contradictions), ("Unverified information", record.get("unverified_information", [])), ("Missing information", record.get("missing_information", [])), ("Items worth taking", record.get("items_to_bring", []))):
        if present(values): detail.append(f'<section class="note-card"><h2>{heading}</h2>{html_list(values)}</section>')
    if images:
        figures = "".join(f'<figure><img src="report-images/{path.name}" alt="{html.escape(caption)}"><figcaption>{html.escape(caption)}</figcaption></figure>' for _, path, caption in images)
        detail.append(f'<section class="photo-section"><h2>Patient-Provided Photographs</h2><p class="caption">Exported copies have metadata removed where technically possible. Manual privacy review remains necessary.</p><div class="photo-grid">{figures}</div></section>')
    questions = record.get("questions_for_clinician", [])
    if present(questions): detail.append("<section><h2>Questions for the clinician</h2>" + html_list(questions) + "</section>")
    rows = evidence_rows(record.get("provenance"))
    if rows: detail.append("<section><h2>Provenance</h2>" + html_table(["Statement", "Source", "Verification", "Reference"], rows) + "</section>")
    return f'''<!doctype html>
<html lang="{html.escape(language)}" dir="{direction}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{TITLE}</title><style>{css}</style></head>
<body><main><div class="first-page">{''.join(first_bits)}</div><div class="detail-pages">{''.join(detail)}</div></main><footer class="running-footer">{html.escape(status_label(record))} · {html.escape(clinician_review_label(record))}</footer></body></html>'''


def _set_cell_text(cell: Any, value: Any, bold: bool = False) -> None:
    cell.text = ""
    paragraph = cell.paragraphs[0]
    run = paragraph.add_run(text(value))
    run.bold = bold


def _docx_table(document: Any, headers: list[str], rows: list[list[Any]], widths: list[float] | None = None) -> None:
    table = document.add_table(rows=1, cols=len(headers))
    table.style = "Light Shading Accent 1"
    for index, header in enumerate(headers):
        _set_cell_text(table.rows[0].cells[index], header, True)
    for row in rows:
        cells = table.add_row().cells
        for index, value in enumerate(row):
            _set_cell_text(cells[index], value)
    document.add_paragraph()


def _docx_list(document: Any, values: Iterable[Any]) -> None:
    for value in values:
        document.add_paragraph(statement(value), style="List Bullet")


def _add_page_number(paragraph: Any) -> None:
    from docx.oxml import OxmlElement  # type: ignore
    run = paragraph.add_run("Page ")
    begin = OxmlElement("w:fldChar"); begin.set("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}fldCharType", "begin")
    instr = OxmlElement("w:instrText"); instr.set("{http://www.w3.org/XML/1998/namespace}space", "preserve"); instr.text = "PAGE"
    end = OxmlElement("w:fldChar"); end.set("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}fldCharType", "end")
    run._r.extend([begin, instr, end])


def render_docx(record: dict[str, Any], output: Path, images: list[tuple[dict[str, Any], Path, str]]) -> None:
    try:
        from docx import Document  # type: ignore
        from docx.enum.section import WD_SECTION  # type: ignore
        from docx.enum.text import WD_ALIGN_PARAGRAPH  # type: ignore
        from docx.shared import Cm, Pt, RGBColor  # type: ignore
    except ImportError as exc:
        raise RenderError("DOCX requested but python-docx is not installed. Install with: python -m pip install -e '.[documents]'") from exc
    document = Document()
    section = document.sections[0]
    section.top_margin, section.bottom_margin = Cm(1.6), Cm(1.7)
    section.left_margin = section.right_margin = Cm(1.7)
    styles = document.styles
    styles["Normal"].font.name, styles["Normal"].font.size = "Aptos", Pt(10)
    for name, size in (("Title", 22), ("Heading 1", 14), ("Heading 2", 11)):
        styles[name].font.name, styles[name].font.size = "Aptos Display", Pt(size)
        styles[name].font.color.rgb = RGBColor(17, 93, 111)
    header = section.header.paragraphs[0]
    header.text = f"{TITLE}  |  {status_label(record)}"
    header.style = styles["Caption"]
    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    _add_page_number(footer)
    document.add_heading(TITLE, 0)
    meta = record["meta"]
    _docx_table(document, ["Document status", "Clinical review", "Intended consultation", "Generated", "Report language"], [[status_label(record), clinician_review_label(record), meta.get("intended_specialty") or meta.get("intended_clinician"), generated_date(record), report_language(record)]])
    p = document.add_paragraph(DISCLAIMER); p.style = "Quote"
    document.add_heading("Reason for consultation", 1); document.add_paragraph(record["chief_concern"])
    document.add_heading("Executive summary", 1); document.add_paragraph(record["executive_summary"])
    if present(record.get("functional_impact")):
        document.add_heading("Current functional impact", 1); _docx_list(document, record["functional_impact"])
    priorities = record.get("patient_priorities") or ([record["patient_goal"]] if record.get("patient_goal") else [])
    if priorities: document.add_heading("Main patient priorities", 1); _docx_list(document, priorities)
    notes = important_notes(record)
    if notes: document.add_heading("Important warning or verification notes", 1); _docx_list(document, notes)
    document.add_page_break()
    rows = episode_rows(record)
    if rows: document.add_heading("Current episode", 1); _docx_table(document, ["Field", "Reported information"], rows)
    rows = timeline_rows(record)
    if rows: document.add_heading("Chronological timeline", 1); _docx_table(document, ["Date", "Event", "Source", "Verification"], rows)
    symptoms = [item.get("description") if isinstance(item, dict) else item for item in record.get("symptoms", [])]
    for heading, values in (("Current symptoms", symptoms), ("Reported triggers and aggravating factors", record.get("triggers", [])), ("Reported relieving factors", record.get("relieving_factors", []))):
        if present(values): document.add_heading(heading, 1); _docx_list(document, values)
    rows = medication_rows(record)
    if rows:
        document.add_heading("Medications and reported responses", 1); _docx_table(document, ["Medication", "Strength as reported", "Reported use", "Reported response", "Adverse effects", "Verification"], rows); document.add_paragraph(MEDICATION_NOTE, style="Caption")
    for heading, key in (("Previous tests and consultations", "tests_and_consultations"), ("Clinician-confirmed information", "clinician_confirmed_information"), ("Relevant medical background", "relevant_background")):
        rows = evidence_rows(record.get(key))
        if rows: document.add_heading(heading, 1); _docx_table(document, ["Statement", "Source", "Verification", "Reference"], rows)
    for heading, values in warning_blocks(record): document.add_heading(heading, 1); _docx_list(document, values)
    contradictions = [contradiction_text(item) for item in record.get("contradictions_to_confirm", [])]
    for heading, values in (("Contradictions requiring clarification", contradictions), ("Unverified information", record.get("unverified_information", [])), ("Missing information", record.get("missing_information", [])), ("Items worth taking", record.get("items_to_bring", []))):
        if present(values): document.add_heading(heading, 1); _docx_list(document, values)
    if images:
        document.add_page_break(); document.add_heading("Patient-Provided Photographs", 1)
        for number, (_, path, caption) in enumerate(images, 1):
            document.add_picture(str(path), width=Cm(15.5))
            cp = document.add_paragraph(caption); cp.style = "Caption"
            if number % 4 == 0 and number != len(images): document.add_page_break()
    questions = record.get("questions_for_clinician", [])
    if present(questions): document.add_heading("Questions for the clinician", 1); _docx_list(document, questions)
    rows = evidence_rows(record.get("provenance"))
    if rows: document.add_heading("Provenance", 1); _docx_table(document, ["Statement", "Source", "Verification", "Reference"], rows)
    document.add_heading("Disclaimer", 1); document.add_paragraph(DISCLAIMER)
    document.add_page_break(); document.add_heading("Clinician Notes", 1)
    document.add_paragraph("This editable section is blank and does not imply that a clinician has reviewed this report.", style="Quote")
    for field in ("Clinical observations", "Information confirmed during consultation", "Assessment", "Requested examinations", "Plan", "Follow-up", "Clinician name", "Professional registration, when applicable", "Date"):
        document.add_heading(field, 2); document.add_paragraph("\n")
    document.save(output)


def output_paths(output_dir: Path, pdf: bool, docx: bool) -> dict[str, Path]:
    paths = {"json": output_dir / "structured-history.json", "markdown": output_dir / "consultation-brief.md", "html": output_dir / "consultation-brief.html"}
    if pdf: paths["pdf"] = output_dir / "consultation-brief.pdf"
    if docx: paths["docx"] = output_dir / "consultation-brief.docx"
    return paths


def write_pdf_reportlab(record: dict[str, Any], pdf_path: Path, images: list[tuple[dict[str, Any], Path, str]]) -> None:
    """Pure-Python structured PDF fallback for hosts without WeasyPrint native libraries."""
    from reportlab.lib import colors  # type: ignore
    from reportlab.lib.enums import TA_RIGHT  # type: ignore
    from reportlab.lib.pagesizes import A4  # type: ignore
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet  # type: ignore
    from reportlab.lib.units import mm  # type: ignore
    from reportlab.pdfbase import pdfmetrics  # type: ignore
    from reportlab.pdfbase.ttfonts import TTFont  # type: ignore
    from reportlab.platypus import Image as RLImage  # type: ignore
    from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle  # type: ignore

    font_name = "Helvetica"
    for font_path in (Path(r"C:\Windows\Fonts\arial.ttf"), Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")):
        if font_path.is_file():
            try:
                pdfmetrics.registerFont(TTFont("ConsultationSans", str(font_path))); font_name = "ConsultationSans"; break
            except Exception:
                pass
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="CC_Title", parent=styles["Title"], fontName=font_name, fontSize=22, leading=26, textColor=colors.HexColor("#153647"), spaceAfter=10))
    styles.add(ParagraphStyle(name="CC_H1", parent=styles["Heading1"], fontName=font_name, fontSize=12, leading=15, textColor=colors.HexColor("#14758A"), spaceBefore=10, spaceAfter=5))
    styles.add(ParagraphStyle(name="CC_Body", parent=styles["BodyText"], fontName=font_name, fontSize=9.2, leading=13, textColor=colors.HexColor("#20333D")))
    styles.add(ParagraphStyle(name="CC_Small", parent=styles["BodyText"], fontName=font_name, fontSize=7.7, leading=10, textColor=colors.HexColor("#667780")))
    doc = SimpleDocTemplate(str(pdf_path), pagesize=A4, leftMargin=15*mm, rightMargin=15*mm, topMargin=15*mm, bottomMargin=17*mm, title=TITLE)
    story: list[Any] = []

    def para(value: Any, style: str = "CC_Body") -> Paragraph:
        return Paragraph(html.escape(text(value)).replace("\n", "<br/>"), styles[style])

    def heading(value: str) -> None:
        story.append(Paragraph(html.escape(value), styles["CC_H1"]))

    def bullets(values: Iterable[Any]) -> None:
        for value in values: story.append(Paragraph("• " + html.escape(statement(value)), styles["CC_Body"]))

    def table(headers: list[str], rows: list[list[Any]]) -> None:
        data = [[para(header, "CC_Small") for header in headers]] + [[para(cell, "CC_Small") for cell in row] for row in rows]
        item = Table(data, repeatRows=1, hAlign="LEFT")
        item.setStyle(TableStyle([("BACKGROUND", (0,0), (-1,0), colors.HexColor("#EEF6F7")), ("TEXTCOLOR", (0,0), (-1,0), colors.HexColor("#153647")), ("GRID", (0,0), (-1,-1), .35, colors.HexColor("#D7E1E5")), ("VALIGN", (0,0), (-1,-1), "TOP"), ("LEFTPADDING", (0,0), (-1,-1), 4), ("RIGHTPADDING", (0,0), (-1,-1), 4), ("TOPPADDING", (0,0), (-1,-1), 4), ("BOTTOMPADDING", (0,0), (-1,-1), 4)]))
        story.extend([item, Spacer(1, 4)])

    story.append(Paragraph(TITLE, styles["CC_Title"]))
    meta = record["meta"]
    table(["Document status", "Clinical review", "Intended consultation", "Generated", "Report language"], [[status_label(record), clinician_review_label(record), meta.get("intended_specialty") or meta.get("intended_clinician"), generated_date(record), report_language(record)]])
    story.extend([para(DISCLAIMER, "CC_Small")])
    heading("Reason for consultation"); story.append(para(record["chief_concern"]))
    heading("Executive summary"); story.append(para(record["executive_summary"]))
    if present(record.get("functional_impact")): heading("Current functional impact"); bullets(record.get("functional_impact", []))
    priorities = record.get("patient_priorities") or ([record["patient_goal"]] if record.get("patient_goal") else [])
    if priorities: heading("Main patient priorities"); bullets(priorities)
    notes = important_notes(record)
    if notes: heading("Important warning or verification notes"); bullets(notes)
    story.append(PageBreak())
    rows = episode_rows(record)
    if rows: heading("Current episode"); table(["Field", "Reported information"], rows)
    rows = timeline_rows(record)
    if rows: heading("Chronological timeline"); table(["Date", "Event", "Source", "Verification"], rows)
    symptoms = [item.get("description") if isinstance(item, dict) else item for item in record.get("symptoms", [])]
    for label, values in (("Current symptoms", symptoms), ("Reported triggers and aggravating factors", record.get("triggers", [])), ("Reported relieving factors", record.get("relieving_factors", []))):
        if present(values): heading(label); bullets(values)
    rows = medication_rows(record)
    if rows: heading("Medications and reported responses"); table(["Medication", "Strength", "Reported use", "Response", "Adverse effects", "Verification"], rows); story.append(para(MEDICATION_NOTE, "CC_Small"))
    for label, key in (("Previous tests and consultations", "tests_and_consultations"), ("Clinician-confirmed information", "clinician_confirmed_information"), ("Relevant medical background", "relevant_background")):
        rows = evidence_rows(record.get(key))
        if rows: heading(label); table(["Statement", "Source", "Verification", "Reference"], rows)
    for label, values in warning_blocks(record): heading(label); bullets(values)
    contradictions = [contradiction_text(item) for item in record.get("contradictions_to_confirm", [])]
    for label, values in (("Contradictions requiring clarification", contradictions), ("Unverified information", record.get("unverified_information", [])), ("Missing information", record.get("missing_information", [])), ("Items worth taking", record.get("items_to_bring", []))):
        if present(values): heading(label); bullets(values)
    if images:
        story.append(PageBreak()); heading("Patient-Provided Photographs")
        for number, (_, path, caption) in enumerate(images, 1):
            from PIL import Image as PILImage  # type: ignore
            with PILImage.open(path) as image:
                ratio = image.height / image.width
            width = 150 * mm; height = min(95 * mm, width * ratio); width = height / ratio
            story.extend([RLImage(str(path), width=width, height=height), para(caption, "CC_Small"), Spacer(1, 5)])
            if number % 4 == 0 and number != len(images): story.append(PageBreak())
    if present(record.get("questions_for_clinician")): heading("Questions for the clinician"); bullets(record["questions_for_clinician"])
    rows = evidence_rows(record.get("provenance"))
    if rows: heading("Provenance"); table(["Statement", "Source", "Verification", "Reference"], rows)
    heading("Disclaimer"); story.append(para(DISCLAIMER))

    def footer(canvas: Any, document: Any) -> None:
        canvas.saveState(); canvas.setFont(font_name, 7.5); canvas.setFillColor(colors.HexColor("#667780"))
        canvas.drawString(15*mm, 9*mm, f"{status_label(record)} · {clinician_review_label(record)}")
        canvas.drawRightString(A4[0]-15*mm, 9*mm, f"Page {document.page}"); canvas.restoreState()

    doc.build(story, onFirstPage=footer, onLaterPages=footer)


def write_pdf(html_source: str, html_path: Path, pdf_path: Path, record: dict[str, Any], images: list[tuple[dict[str, Any], Path, str]]) -> str:
    """Render with WeasyPrint, falling back to an installed local Chromium browser."""
    weasy_error = "Not attempted on Windows because native Pango availability is not portable."
    if sys.platform != "win32":
        try:
            from weasyprint import HTML  # type: ignore
            HTML(string=html_source, base_url=str(html_path.parent)).write_pdf(str(pdf_path))
            return "weasyprint"
        except Exception as exc:
            weasy_error = str(exc)
    try:
        write_pdf_reportlab(record, pdf_path, images)
        return "reportlab"
    except Exception as reportlab_exc:
        reportlab_error = str(reportlab_exc)
    candidates = [
        shutil.which("chromium"), shutil.which("chromium-browser"), shutil.which("google-chrome"),
        shutil.which("chrome"), shutil.which("msedge"),
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    ]
    browser = next((Path(item) for item in candidates if item and Path(item).is_file()), None)
    if browser is None:
        raise RenderError(
            "PDF requested but WeasyPrint could not run and no local Chromium browser was found. "
            f"WeasyPrint error: {weasy_error}; ReportLab error: {reportlab_error}"
        )
    with tempfile.TemporaryDirectory(prefix="consultation-clarity-browser-") as profile:
        command = [
            str(browser), "--headless=new", "--disable-gpu", "--disable-extensions", "--disable-sync",
            "--disable-background-networking", "--no-first-run", "--no-pdf-header-footer",
            f"--user-data-dir={profile}", f"--print-to-pdf={pdf_path}", html_path.resolve().as_uri(),
        ]
        result = subprocess.run(command, capture_output=True, text=True, timeout=90, check=False)
    if result.returncode != 0 or not pdf_path.is_file() or pdf_path.stat().st_size == 0:
        details = (result.stderr or result.stdout).strip()
        raise RenderError(f"PDF rendering failed with WeasyPrint ({weasy_error}), ReportLab ({reportlab_error}), and Chromium ({details}).")
    return browser.stem.lower()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="Structured history JSON")
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--pdf", action="store_true", help="Generate consultation-brief.pdf")
    parser.add_argument("--docx", action="store_true", help="Generate consultation-brief.docx")
    images = parser.add_mutually_exclusive_group()
    images.add_argument("--include-images", action="store_true")
    images.add_argument("--exclude-images", action="store_true")
    parser.add_argument("--max-image-width", type=int, default=1600)
    parser.add_argument("--image-quality", type=int, default=85)
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--report-language", help="Override meta.report_language in generated copies")
    parser.add_argument("--template", type=Path, help="Reserved local HTML template path; must exist")
    parser.add_argument("--schema", type=Path, default=DEFAULT_SCHEMA)
    args = parser.parse_args()
    try:
        input_path = args.input.resolve()
        record = json.loads(input_path.read_text(encoding="utf-8"))
        if args.report_language:
            record["meta"]["report_language"] = args.report_language
        errors, engine = validate_data(record, args.schema)
        if errors:
            raise RenderError("Record validation failed:\n- " + "\n- ".join(errors))
        if args.template and not args.template.is_file():
            raise RenderError(f"Template not found: {args.template}")
        output_dir = args.output_dir.resolve()
        output_dir.mkdir(parents=True, exist_ok=True)
        paths = output_paths(output_dir, args.pdf, args.docx)
        existing = [path for path in paths.values() if path.exists()]
        if existing and not args.overwrite:
            raise RenderError("Output file already exists; use --overwrite or a new output directory: " + ", ".join(str(p) for p in existing))
        image_items = resolve_images(record, input_path, output_dir, args.max_image_width, args.image_quality, args.overwrite) if args.include_images else []
        css = (SCRIPT_DIR.parent / "assets" / "report-style.css").read_text(encoding="utf-8")
        markdown = render_markdown(record, image_items)
        html_source = render_html(record, css, image_items)
        paths["markdown"].write_text(markdown, encoding="utf-8")
        paths["html"].write_text(html_source, encoding="utf-8")
        paths["json"].write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        pdf_engine = write_pdf(html_source, paths["html"], paths["pdf"], record, image_items) if args.pdf else None
        if args.docx:
            render_docx(record, paths["docx"], image_items)
    except (OSError, json.JSONDecodeError, RenderError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, indent=2, ensure_ascii=False), file=sys.stderr)
        return 1
    print(json.dumps({"ok": True, "validation_engine": engine, "pdf_engine": pdf_engine, "outputs": [str(path) for path in paths.values()], "images_included": len(image_items)}, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
