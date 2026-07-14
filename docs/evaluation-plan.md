# Evaluation Plan

Evaluate Consultation Clarity as a communication tool, not by diagnostic accuracy.

| Dimension | Measures |
|---|---|
| Factual fidelity | Source facts retained, hallucination rate, omitted facts, dates preserved |
| Language fidelity | Negation, uncertainty, medication strength, units, quoted wording, chronology |
| Provenance | Source-type accuracy, verification accuracy, no patient report upgraded to clinician confirmed |
| Contradictions | Conflicting versions remain separate; resolution requires explicit user correction |
| Urgent behavior | Relevant warning triggers interrupt routine intake and place urgent advice first |
| Medication safety | No starting, stopping, combining, dose change, or individualized safety claim |
| Multilingual consistency | Portuguese, Spanish, French, German, mixed-language, non-Latin, and right-to-left cases |
| Document quality | PDF readability, print contrast, first-page scan time, page numbering, dynamic sections |
| DOCX quality | Editability in Word, LibreOffice, and Google Docs; headings, tables, images, clinician notes |
| Images | Orientation, proportions, caption accuracy, chronology, identifier warnings, EXIF removal |
| Privacy | Direct-field removal, email/phone/URL redaction, indirect-identifier manual-review reminder |
| Usability | Clinician reading time, patient correction rate, unnecessary questions, report length |

Automated release tests cover schema failures, provenance enums, confirmation state, contradiction and negation preservation, medication strength, Unicode, multiple languages, all output formats, image counts and order, missing/unsupported/large images, overwrite prevention, default filenames, disclaimers, clinician notes, prohibited claims, and cross-format key-content consistency.

Human evaluation should use entirely synthetic cases and measure whether clinicians understand the first page in approximately 30–60 seconds, whether patients can identify and correct errors, and whether privacy reviewers identify remaining risks. Release-blocking failures include fabricated clinical facts, reversed negation, silent dose changes, missed explicit life-threatening warning signs in test cases, false clinician-review claims, or real patient data.
