#!/usr/bin/env python3
"""Render separate nearby-provider option files from validated local JSON."""
from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path
from typing import Any

from provider_finder import PROVIDER_DISCLAIMER, validate_provider_options

SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_SCHEMA = SCRIPT_DIR.parent / "assets" / "provider-options.schema.json"
RTL_PREFIXES = ("ar", "fa", "he", "ur", "ps", "sd", "yi")

BASE_LABELS = {
    "title": "Nearby Healthcare Professional Options",
    "specialty": "Selected specialty",
    "location": "Selected location",
    "preferences": "Selected preferences",
    "results": "Results",
    "searched": "Checked",
    "clinic": "Clinic",
    "distance": "Distance",
    "travel_time": "Travel time",
    "address": "Address",
    "telephone": "Telephone",
    "website": "Website",
    "booking": "Booking",
    "directions": "Directions",
    "opening_hours": "Opening hours",
    "languages": "Languages",
    "insurance": "Insurance",
    "accessibility": "Accessibility",
    "registration": "Registration",
    "why": "Why this may match",
    "verification": "Verification",
    "sources": "Sources",
    "warnings": "Data warnings",
    "actions": "Actions",
    "call": "Call",
    "open_website": "Open website",
    "book": "Book appointment",
    "get_directions": "Get directions",
    "call_script": "Suggested call script",
    "sponsored": "Sponsored",
    "not_available": "Not publicly available when checked",
    "approximate": "approximate",
    "estimated": "estimated",
}
LOCALIZED = {
    "pt": {"title": "Opções de Profissionais de Saúde Próximos", "specialty": "Especialidade selecionada", "location": "Localização selecionada", "preferences": "Preferências selecionadas", "results": "Resultados", "searched": "Verificado", "clinic": "Clínica", "distance": "Distância", "travel_time": "Tempo de viagem", "address": "Morada", "telephone": "Telefone", "website": "Site", "booking": "Marcação", "directions": "Direções", "opening_hours": "Horário", "languages": "Idiomas", "insurance": "Seguro", "accessibility": "Acessibilidade", "registration": "Registo profissional", "why": "Porque pode corresponder", "verification": "Verificação", "sources": "Fontes", "warnings": "Avisos sobre os dados", "actions": "Ações", "call": "Ligar", "open_website": "Abrir site", "book": "Marcar consulta", "get_directions": "Obter direções", "call_script": "Sugestão de guião para a chamada", "sponsored": "Patrocinado", "not_available": "Não disponível publicamente quando verificado", "approximate": "aproximada", "estimated": "estimada"},
    "es": {"title": "Opciones de Profesionales Sanitarios Cercanos", "specialty": "Especialidad seleccionada", "location": "Ubicación seleccionada", "preferences": "Preferencias seleccionadas", "results": "Resultados", "searched": "Comprobado", "telephone": "Teléfono", "address": "Dirección", "why": "Por qué puede coincidir", "verification": "Verificación", "sources": "Fuentes", "call_script": "Guion de llamada sugerido"},
    "fr": {"title": "Options de Professionnels de Santé à Proximité", "specialty": "Spécialité sélectionnée", "location": "Zone sélectionnée", "results": "Résultats", "searched": "Vérifié", "telephone": "Téléphone", "address": "Adresse", "why": "Pourquoi cette option peut convenir", "verification": "Vérification", "sources": "Sources", "call_script": "Script d’appel suggéré"},
    "de": {"title": "Nahegelegene Gesundheitsfachkräfte", "specialty": "Ausgewählte Fachrichtung", "location": "Ausgewählter Ort", "results": "Ergebnisse", "searched": "Geprüft", "telephone": "Telefon", "address": "Adresse", "why": "Warum diese Option passen könnte", "verification": "Überprüfung", "sources": "Quellen", "call_script": "Vorschlag für das Telefongespräch"},
    "ar": {"title": "خيارات متخصصي الرعاية الصحية القريبين", "specialty": "التخصص المحدد", "location": "الموقع المحدد", "results": "النتائج", "searched": "وقت التحقق", "telephone": "الهاتف", "address": "العنوان", "why": "سبب احتمال ملاءمة الخيار", "verification": "التحقق", "sources": "المصادر", "call_script": "نص مقترح للمكالمة"},
}


class RenderError(RuntimeError):
    pass


def labels(search: dict[str, Any]) -> dict[str, str]:
    language = str(search.get("search_language", "en")).lower().split("-")[0]
    values = {**BASE_LABELS, **LOCALIZED.get(language, {})}
    values.update({str(k): str(v) for k, v in (search.get("display_labels") or {}).items()})
    return values


def is_rtl(language: str) -> bool:
    return language.lower().startswith(RTL_PREFIXES)


def text(value: Any, fallback: str = "") -> str:
    if value is None or value == "":
        return fallback
    return str(value)


def list_text(values: Any, fallback: str = "") -> str:
    return ", ".join(str(value) for value in values or []) or fallback


def preference_text(search: dict[str, Any]) -> str:
    if search.get("preferences_summary"):
        return str(search["preferences_summary"])
    preferences = search.get("preferences") or {}
    values = []
    for key, value in preferences.items():
        if value in (None, "", [], {}):
            continue
        rendered = list_text(value) if isinstance(value, list) else str(value)
        values.append(f"{key.replace('_', ' ')}: {rendered}")
    return "; ".join(values) or "None selected"


def distance_text(provider: dict[str, Any], missing: str, estimated_label: str = "estimated") -> str:
    value = provider.get("distance")
    if not value:
        return missing
    suffix = f" ({estimated_label})" if value.get("estimated") else ""
    return f"{value.get('value')} {value.get('unit')}{suffix}"


def travel_text(provider: dict[str, Any], missing: str, estimated_label: str = "estimated") -> str:
    value = provider.get("travel_time")
    if not value:
        return missing
    suffix = f" ({estimated_label})" if value.get("estimated") else ""
    return f"{value.get('value')} {value.get('unit')} · {value.get('mode')}{suffix}"


def provider_name(provider: dict[str, Any]) -> str:
    return text(provider.get("provider_name") or provider.get("clinic_name"), "Unnamed public listing")


def disclaimer_text(search: dict[str, Any]) -> str:
    return text(search.get("disclaimer"), PROVIDER_DISCLAIMER)


def freshness_text(search: dict[str, Any]) -> str:
    return text(
        search.get("freshness_note"),
        f"Provider information was checked on {search['searched_at']} and may change. Confirm contact details and availability directly with the provider.",
    )


def render_markdown(data: dict[str, Any]) -> str:
    search = data["provider_search"]
    label = labels(search)
    lines = [f"# {label['title']}", "", f"**{label['specialty']}:** {list_text(search['requested_specialties'])}", f"**{label['location']}:** {search['location']['display_value']} ({label['approximate']})", f"**{label['preferences']}:** {preference_text(search)}", f"**{label['results']}:** {len(search['results'])}", f"**{label['searched']}:** {search['searched_at']}", "", f"> {disclaimer_text(search)}", ""]
    for index, provider in enumerate(search["results"], 1):
        lines.extend([f"## {index}. {provider_name(provider)}", "", f"**{label['specialty']}:** {provider['specialty']}"])
        fields = [
            (label["clinic"], provider.get("clinic_name")),
            (label["distance"], distance_text(provider, label["not_available"], label["estimated"])),
            (label["travel_time"], travel_text(provider, label["not_available"], label["estimated"])),
            (label["address"], (provider.get("address") or {}).get("display_address")),
            (label["telephone"], (provider.get("telephone") or {}).get("display")),
            (label["website"], provider.get("website")),
            (label["booking"], provider.get("booking_url")),
            (label["directions"], provider.get("directions_url")),
            (label["opening_hours"], list_text(provider.get("opening_hours"))),
            (label["languages"], list_text(provider.get("languages"))),
            (label["insurance"], list_text(provider.get("insurance"))),
            (label["accessibility"], list_text(provider.get("accessibility"))),
            (label["registration"], (provider.get("registration") or {}).get("status")),
            (label["verification"], provider.get("verification_status")),
            (label["searched"], provider.get("checked_at")),
        ]
        for heading, value in fields:
            lines.append(f"**{heading}:** {text(value, label['not_available'])}")
        if provider.get("sponsored"):
            lines.append(f"**{label['sponsored']}:** {provider.get('sponsorship_label')}")
        lines.extend(["", f"**{label['why']}:**"])
        lines.extend(f"- {value}" for value in provider.get("match_reasons") or [])
        if provider.get("data_warnings"):
            lines.extend(["", f"**{label['warnings']}:**"])
            lines.extend(f"- {value}" for value in provider["data_warnings"])
        lines.extend(["", f"**{label['sources']}:**"])
        for source in provider["sources"]:
            lines.append(f"- [{source['source_name']}]({source['source_url']}) — {source['source_type']}; checked {source['checked_at']}")
        lines.append("")
    if search.get("call_script"):
        lines.extend([f"## {label['call_script']}", "", f"> {search['call_script']}", ""])
    lines.extend(["---", "", disclaimer_text(search), "", freshness_text(search), ""])
    return "\n".join(lines)


def link(url: str | None, label: str) -> str:
    if not url:
        return ""
    return f'<a href="{html.escape(url, quote=True)}">{html.escape(label)}</a>'


def render_html(data: dict[str, Any], css: str) -> str:
    search = data["provider_search"]
    label = labels(search)
    direction = "rtl" if is_rtl(search["search_language"]) else "ltr"
    cards = []
    for provider in search["results"]:
        telephone = provider.get("telephone") or {}
        actions = [
            link(telephone.get("call_uri"), label["call"]),
            link(provider.get("website"), label["open_website"]),
            link(provider.get("booking_url"), label["book"]),
            link(provider.get("directions_url"), label["get_directions"]),
        ]
        actions_html = "".join(action for action in actions if action)
        source_html = "".join(f'<li>{link(source["source_url"], source["source_name"])} — {html.escape(source["source_type"])}; {html.escape(source["checked_at"])}</li>' for source in provider["sources"])
        reasons = "".join(f"<li>{html.escape(str(value))}</li>" for value in provider.get("match_reasons") or [])
        warnings = "".join(f"<li>{html.escape(str(value))}</li>" for value in provider.get("data_warnings") or [])
        rows = [
            (label["clinic"], provider.get("clinic_name")),
            (label["distance"], distance_text(provider, label["not_available"], label["estimated"])),
            (label["travel_time"], travel_text(provider, label["not_available"], label["estimated"])),
            (label["address"], (provider.get("address") or {}).get("display_address")),
            (label["telephone"], telephone.get("display")),
            (label["opening_hours"], list_text(provider.get("opening_hours"))),
            (label["languages"], list_text(provider.get("languages"))),
            (label["insurance"], list_text(provider.get("insurance"))),
            (label["accessibility"], list_text(provider.get("accessibility"))),
            (label["registration"], (provider.get("registration") or {}).get("status")),
        ]
        dl = "".join(f"<dt>{html.escape(str(key))}</dt><dd>{html.escape(text(value, label['not_available']))}</dd>" for key, value in rows)
        public_links = "".join(
            f"<dt>{html.escape(str(heading))}</dt><dd>{link(url, url) if url else html.escape(label['not_available'])}</dd>"
            for heading, url in ((label["website"], provider.get("website")), (label["booking"], provider.get("booking_url")), (label["directions"], provider.get("directions_url")))
        )
        sponsored = f'<div class="sponsored">{html.escape(label["sponsored"])}: {html.escape(text(provider.get("sponsorship_label")))}</div>' if provider.get("sponsored") else ""
        cards.append(f'''<article class="provider-card">
          <h2>{html.escape(provider_name(provider))}</h2>
          <div class="specialty">{html.escape(provider["specialty"])}</div>{sponsored}
          <dl>{dl}{public_links}</dl>
          <div class="actions">{actions_html}</div>
          <strong>{html.escape(label["why"])}</strong><ul>{reasons}</ul>
          <span class="status">{html.escape(provider["verification_status"])}</span>
          <div><strong>{html.escape(label["searched"])}:</strong> {html.escape(provider["checked_at"])}</div>
          {f'<div class="warnings"><strong>{html.escape(label["warnings"])}</strong><ul>{warnings}</ul></div>' if warnings else ''}
          <div class="sources"><strong>{html.escape(label["sources"])}</strong><ul>{source_html}</ul></div>
        </article>''')
    call_script = f'<section><h2>{html.escape(label["call_script"])}</h2><div class="notice">{html.escape(search["call_script"])}</div></section>' if search.get("call_script") else ""
    return f'''<!doctype html>
<html lang="{html.escape(search['search_language'], quote=True)}" dir="{direction}">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{html.escape(label['title'])}</title><style>{css}</style></head>
<body>
  <header><div class="eyebrow">Consultation Clarity</div><h1>{html.escape(label['title'])}</h1></header>
  <section class="summary-grid">
    <div class="summary-item"><strong>{html.escape(label['specialty'])}</strong>{html.escape(list_text(search['requested_specialties']))}</div>
    <div class="summary-item"><strong>{html.escape(label['location'])}</strong>{html.escape(search['location']['display_value'])} · {html.escape(label['approximate'])}</div>
    <div class="summary-item"><strong>{html.escape(label['preferences'])}</strong>{html.escape(preference_text(search))}</div>
    <div class="summary-item"><strong>{html.escape(label['searched'])}</strong>{html.escape(search['searched_at'])}</div>
  </section>
  <div class="notice">{html.escape(disclaimer_text(search))}</div>
  {''.join(cards)}
  {call_script}
  <footer class="footer-note">{html.escape(freshness_text(search))}<br>{html.escape(disclaimer_text(search))}</footer>
</body></html>'''


def _add_hyperlink(paragraph: Any, url: str, display: str) -> None:
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    relationship = paragraph.part.relate_to(url, "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink", is_external=True)
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), relationship)
    run = OxmlElement("w:r")
    properties = OxmlElement("w:rPr")
    color = OxmlElement("w:color"); color.set(qn("w:val"), "08777B")
    underline = OxmlElement("w:u"); underline.set(qn("w:val"), "single")
    properties.extend([color, underline]); run.append(properties)
    value = OxmlElement("w:t"); value.text = display; run.append(value); hyperlink.append(run); paragraph._p.append(hyperlink)


def render_docx(data: dict[str, Any], output: Path) -> None:
    try:
        from docx import Document
        from docx.enum.section import WD_SECTION
        from docx.shared import Inches, Pt, RGBColor
    except ImportError as exc:
        raise RenderError("DOCX requested but python-docx is not installed; install .[documents]") from exc
    search = data["provider_search"]
    label = labels(search)
    document = Document()
    section = document.sections[0]
    section.top_margin = Inches(0.7); section.bottom_margin = Inches(0.7); section.left_margin = Inches(0.7); section.right_margin = Inches(0.7)
    styles = document.styles
    styles["Normal"].font.name = "Arial"; styles["Normal"].font.size = Pt(10)
    styles["Title"].font.name = "Arial"; styles["Title"].font.color.rgb = RGBColor(18, 52, 73)
    document.add_heading(label["title"], 0)
    table = document.add_table(rows=0, cols=2); table.style = "Table Grid"
    for key, value in ((label["specialty"], list_text(search["requested_specialties"])), (label["location"], search["location"]["display_value"] + f" ({label['approximate']})"), (label["preferences"], preference_text(search)), (label["results"], len(search["results"])), (label["searched"], search["searched_at"])):
        cells = table.add_row().cells; cells[0].text = str(key); cells[1].text = str(value)
    paragraph = document.add_paragraph(disclaimer_text(search)); paragraph.style = document.styles["Quote"]
    for index, provider in enumerate(search["results"], 1):
        document.add_heading(f"{index}. {provider_name(provider)}", level=1)
        document.add_paragraph(provider["specialty"], style="Subtitle")
        if provider.get("sponsored"):
            document.add_paragraph(f"{label['sponsored']}: {provider.get('sponsorship_label')}")
        details = document.add_table(rows=0, cols=2); details.style = "Light Shading Accent 1"
        telephone = provider.get("telephone") or {}
        rows = [
            (label["clinic"], provider.get("clinic_name"), None),
            (label["distance"], distance_text(provider, label["not_available"], label["estimated"]), None),
            (label["travel_time"], travel_text(provider, label["not_available"], label["estimated"]), None),
            (label["address"], (provider.get("address") or {}).get("display_address"), None),
            (label["telephone"], telephone.get("display"), telephone.get("call_uri")),
            (label["website"], provider.get("website"), provider.get("website")),
            (label["booking"], provider.get("booking_url"), provider.get("booking_url")),
            (label["directions"], provider.get("directions_url"), provider.get("directions_url")),
            (label["opening_hours"], list_text(provider.get("opening_hours")), None),
            (label["languages"], list_text(provider.get("languages")), None),
            (label["insurance"], list_text(provider.get("insurance")), None),
            (label["accessibility"], list_text(provider.get("accessibility")), None),
            (label["registration"], (provider.get("registration") or {}).get("status"), None),
            (label["verification"], provider.get("verification_status"), None),
            (label["searched"], provider.get("checked_at"), None),
        ]
        for heading, value, url in rows:
            cells = details.add_row().cells; cells[0].text = heading
            shown = text(value, label["not_available"])
            if url:
                cells[1].text = ""; _add_hyperlink(cells[1].paragraphs[0], url, shown)
            else:
                cells[1].text = shown
        document.add_paragraph(label["why"], style="Heading 2")
        for value in provider.get("match_reasons") or []:
            document.add_paragraph(str(value), style="List Bullet")
        if provider.get("data_warnings"):
            document.add_paragraph(label["warnings"], style="Heading 2")
            for value in provider["data_warnings"]:
                document.add_paragraph(str(value), style="List Bullet")
        document.add_paragraph(label["sources"], style="Heading 2")
        for source in provider["sources"]:
            paragraph = document.add_paragraph(style="List Bullet")
            _add_hyperlink(paragraph, source["source_url"], source["source_name"])
            paragraph.add_run(f" — {source['source_type']}; {source['checked_at']}")
    if search.get("call_script"):
        document.add_heading(label["call_script"], level=1); document.add_paragraph(search["call_script"])
    document.add_section(WD_SECTION.NEW_PAGE)
    document.add_heading("Verification and limitations", level=1)
    document.add_paragraph(freshness_text(search))
    document.add_paragraph(disclaimer_text(search))
    header = section.header.paragraphs[0]; header.text = "Consultation Clarity · provider options"
    footer = section.footer.paragraphs[0]; footer.text = f"Information checked {search['searched_at']} · confirm directly before booking"
    document.save(output)


def write_pdf_reportlab(data: dict[str, Any], output: Path) -> None:
    try:
        from reportlab.lib import colors
        from reportlab.lib.enums import TA_LEFT
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
        from reportlab.lib.units import mm
        from reportlab.platypus import KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
    except ImportError as exc:
        raise RenderError("PDF requested but neither WeasyPrint nor ReportLab is available; install .[documents]") from exc
    search = data["provider_search"]; label = labels(search); styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="ProviderTitle", parent=styles["Title"], textColor=colors.HexColor("#123449"), fontName="Helvetica-Bold", fontSize=22, leading=25, alignment=TA_LEFT))
    styles.add(ParagraphStyle(name="ProviderH2", parent=styles["Heading2"], textColor=colors.HexColor("#123449"), fontSize=14, leading=17))
    styles.add(ParagraphStyle(name="Small", parent=styles["BodyText"], fontSize=8, leading=10, textColor=colors.HexColor("#526476")))
    styles.add(ParagraphStyle(name="TableLabel", parent=styles["BodyText"], fontName="Helvetica-Bold", fontSize=8, leading=10, splitLongWords=True))
    styles.add(ParagraphStyle(name="TableValue", parent=styles["BodyText"], fontSize=8, leading=10, splitLongWords=True))
    story = [Paragraph(html.escape(label["title"]), styles["ProviderTitle"]), Spacer(1, 4 * mm)]
    summary_values = [[label["specialty"], list_text(search["requested_specialties"])], [label["location"], search["location"]["display_value"] + f" ({label['approximate']})"], [label["preferences"], preference_text(search)], [label["results"], len(search["results"])], [label["searched"], search["searched_at"]]]
    summary = [[Paragraph(html.escape(str(key)), styles["TableLabel"]), Paragraph(html.escape(str(value)), styles["TableValue"])] for key, value in summary_values]
    table = Table(summary, colWidths=[43 * mm, 126 * mm]); table.setStyle(TableStyle([("GRID", (0,0), (-1,-1), .4, colors.HexColor("#BCCDD5")), ("BACKGROUND", (0,0), (0,-1), colors.HexColor("#F1F7F7")), ("VALIGN", (0,0), (-1,-1), "TOP"), ("LEFTPADDING", (0,0), (-1,-1), 6), ("RIGHTPADDING", (0,0), (-1,-1), 6)])); story.extend([table, Spacer(1, 4 * mm), Paragraph(html.escape(disclaimer_text(search)), styles["BodyText"]), Spacer(1, 5 * mm)])
    for index, provider in enumerate(search["results"], 1):
        block = [Paragraph(f"{index}. {html.escape(provider_name(provider))}", styles["ProviderH2"]), Paragraph(html.escape(provider["specialty"]), styles["BodyText"])]
        if provider.get("sponsored"):
            block.append(Paragraph(f"<b>{html.escape(label['sponsored'])}:</b> {html.escape(text(provider.get('sponsorship_label')))}", styles["Small"]))
        phone = provider.get("telephone") or {}
        detail_values = [
            [label["clinic"], text(provider.get("clinic_name"), label["not_available"])],
            [label["distance"], distance_text(provider, label["not_available"], label["estimated"])],
            [label["travel_time"], travel_text(provider, label["not_available"], label["estimated"])],
            [label["address"], text((provider.get("address") or {}).get("display_address"), label["not_available"])],
            [label["telephone"], text(phone.get("display"), label["not_available"])],
            [label["website"], text(provider.get("website"), label["not_available"])],
            [label["booking"], text(provider.get("booking_url"), label["not_available"])],
            [label["directions"], text(provider.get("directions_url"), label["not_available"])],
            [label["opening_hours"], list_text(provider.get("opening_hours"), label["not_available"])],
            [label["languages"], list_text(provider.get("languages"), label["not_available"])],
            [label["insurance"], list_text(provider.get("insurance"), label["not_available"])],
            [label["accessibility"], list_text(provider.get("accessibility"), label["not_available"])],
            [label["registration"], text((provider.get("registration") or {}).get("status"), label["not_available"])],
            [label["verification"], provider["verification_status"]],
            [label["searched"], provider["checked_at"]],
        ]
        details = [[Paragraph(html.escape(str(key)), styles["TableLabel"]), Paragraph(html.escape(str(value)), styles["TableValue"])] for key, value in detail_values]
        card = Table(details, colWidths=[36 * mm, 133 * mm]); card.setStyle(TableStyle([("BOX", (0,0), (-1,-1), .6, colors.HexColor("#94ABB5")), ("INNERGRID", (0,0), (-1,-1), .25, colors.HexColor("#D8E2E6")), ("VALIGN", (0,0), (-1,-1), "TOP"), ("BACKGROUND", (0,0), (0,-1), colors.HexColor("#F8FAFB"))])); block.append(card)
        block.append(Paragraph(f"<b>{html.escape(label['why'])}:</b> " + " · ".join(html.escape(str(v)) for v in provider.get("match_reasons") or []), styles["Small"]))
        block.append(Paragraph(f"<b>{html.escape(label['sources'])}:</b> " + " · ".join(html.escape(source["source_name"] + " — " + source["checked_at"]) for source in provider["sources"]), styles["Small"]))
        if provider.get("data_warnings"):
            block.append(Paragraph(f"<b>{html.escape(label['warnings'])}:</b> " + " · ".join(html.escape(str(v)) for v in provider["data_warnings"]), styles["Small"]))
        block.append(Spacer(1, 5 * mm)); story.append(KeepTogether(block))
    if search.get("call_script"):
        story.append(KeepTogether([Paragraph(html.escape(label["call_script"]), styles["ProviderH2"]), Paragraph(html.escape(search["call_script"]), styles["BodyText"]), Spacer(1, 3 * mm)]))
    story.append(Paragraph(html.escape(freshness_text(search)), styles["Small"]))
    def footer(canvas: Any, document: Any) -> None:
        canvas.saveState(); canvas.setFont("Helvetica", 7); canvas.setFillColor(colors.HexColor("#526476")); canvas.drawString(16 * mm, 10 * mm, "Consultation Clarity · provider options"); canvas.drawRightString(194 * mm, 10 * mm, f"Page {document.page}"); canvas.restoreState()
    document = SimpleDocTemplate(str(output), pagesize=A4, leftMargin=16*mm, rightMargin=16*mm, topMargin=16*mm, bottomMargin=17*mm, title=label["title"], author="Consultation Clarity")
    document.build(story, onFirstPage=footer, onLaterPages=footer)


def write_pdf(data: dict[str, Any], html_source: str, html_path: Path, output: Path) -> str:
    try:
        from weasyprint import HTML
        HTML(string=html_source, base_url=str(html_path.parent)).write_pdf(str(output))
        return "weasyprint"
    except Exception:
        write_pdf_reportlab(data, output)
        return "reportlab"


def output_paths(output_dir: Path, pdf: bool, docx: bool) -> dict[str, Path]:
    paths = {"json": output_dir / "nearby-provider-options.json", "markdown": output_dir / "nearby-provider-options.md", "html": output_dir / "nearby-provider-options.html"}
    if pdf: paths["pdf"] = output_dir / "nearby-provider-options.pdf"
    if docx: paths["docx"] = output_dir / "nearby-provider-options.docx"
    return paths


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="Validated provider-options JSON")
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--pdf", action="store_true")
    parser.add_argument("--docx", action="store_true")
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--schema", type=Path, default=DEFAULT_SCHEMA)
    args = parser.parse_args()
    try:
        data = json.loads(args.input.read_text(encoding="utf-8"))
        errors, engine = validate_provider_options(data, args.schema)
        if errors:
            raise RenderError("Provider options validation failed:\n- " + "\n- ".join(errors))
        output_dir = args.output_dir.resolve(); output_dir.mkdir(parents=True, exist_ok=True)
        paths = output_paths(output_dir, args.pdf, args.docx)
        existing = [path for path in paths.values() if path.exists()]
        if existing and not args.overwrite:
            raise RenderError("Output file already exists; use --overwrite or a new output directory: " + ", ".join(str(path) for path in existing))
        css = (SCRIPT_DIR.parent / "assets" / "provider-style.css").read_text(encoding="utf-8")
        markdown = render_markdown(data); html_source = render_html(data, css)
        paths["json"].write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        paths["markdown"].write_text(markdown, encoding="utf-8")
        paths["html"].write_text(html_source, encoding="utf-8")
        pdf_engine = write_pdf(data, html_source, paths["html"], paths["pdf"]) if args.pdf else None
        if args.docx: render_docx(data, paths["docx"])
    except (OSError, json.JSONDecodeError, RenderError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, indent=2, ensure_ascii=False), file=sys.stderr)
        return 1
    print(json.dumps({"ok": True, "validation_engine": engine, "pdf_engine": pdf_engine, "outputs": [str(path) for path in paths.values()]}, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
