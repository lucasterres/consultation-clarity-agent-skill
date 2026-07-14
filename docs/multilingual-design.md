# Multilingual Design

The runtime follows the language of the user's latest substantive message. It does not switch because of quoted text, an attachment, or an earlier turn. Mixed-language conversations remain supported, and the user may choose a report language different from the interview language.

Medication brands, examination names, clinician names, product names, and quoted document wording remain unchanged unless the user requests translation or a standard local translation is unambiguous. Translation preserves negation, uncertainty, and qualifiers and is labeled when document wording is translated.

Structured dates use ISO `YYYY-MM-DD` or `null` when unknown. Human-readable dates follow the report locale and remain explicitly approximate. User units are preserved. Converted units appear only when useful and clearly labeled as conversions.

JSON, Markdown, HTML, PDF, and DOCX preserve Unicode. HTML sets `dir="rtl"` for Arabic, Hebrew, Persian, Urdu, and related language tags. DOCX uses robust inline layout and standard fonts; right-to-left output still needs testing in the intended editor because font and application support varies.

Automated tests cover Portuguese, Spanish, and non-Latin text. Future evaluation should expand to mixed scripts, bidirectional medication names and units, locale-specific dates, and human review by native speakers.
