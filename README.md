# Consultation Clarity

**Better clinical conversations through clearer patient histories.**

Consultation Clarity is an open-source, multilingual Agent Skill that turns a complex health story, conversation, document collection, or set of patient-provided photographs into a concise consultation brief for a healthcare professional.

> People should not lose the opportunity to be understood simply because they struggle to summarize a complex health history during a short appointment.

It is a communication assistant and consultation-preparation tool. It is not an autonomous doctor, diagnostic engine, emergency service, prescription tool, medical-record system, certified medical device, or replacement for clinical judgment.

## The communication problem

A short appointment may need to cover years of changing symptoms, repeated episodes, medication names and responses, tests, photographs, functional limitations, contradictory memories, and questions the patient does not want to forget. People may explain events out of order, omit daily impact, or mix documented findings with assumptions. Consultation Clarity helps organize that material without pretending to determine its medical meaning.

## What the skill does

- Runs a selective guided interview with one or two questions at a time.
- Transforms an existing narrative, chat, transcript, note, PDF, photograph, or file collection.
- Updates a previous structured history while preserving it and appending a change log.
- Creates compact appointment preparation and emergency handoff summaries.
- Separates patient reports, caregiver reports, uploaded material, document extraction, clinician-confirmed information, AI organization, and unknown sources.
- Preserves uncertainty, negation, approximate dates, medication strengths, and contradictions.
- Requests explicit user correction before confirmation.
- Generates validated JSON, Markdown, HTML, professional PDF, and editable DOCX.
- Works in the language of the user's latest substantive message and supports a different report language.
- Optionally finds nearby healthcare professionals after consent, verifies public details, explains practical-fit ranking, and creates separate call-ready provider-option files.

The skill never diagnoses, states disease probabilities, recommends medication changes or personalized doses, interprets raw medical imaging as a radiologist, invents missing facts, or claims medical review without recorded evidence.

## Workflow

```text
User narrative
  → guided interview or direct transformation
  → structured history
  → document and image extraction
  → provenance classification
  → contradiction detection
  → user verification
  → PDF, DOCX, HTML, Markdown, and JSON
  → optional nearby professional search with consent
  → separate provider options with sources and timestamps
```

Full intake asks only relevant questions: main concern and goal, current episode, symptom sequence, recurrence pattern, function, triggers and relief, medications as reported, previous assessment, relevant background, warning signs, missing details, and patient priorities. It does not force an exhaustive medical questionnaire.

Before final output, the skill asks:

> Does this accurately represent what happened? Please correct anything that is wrong, incomplete, or uncertain.

The record is marked `confirmed_by_user`, `partially_confirmed`, or `not_confirmed`. Continued conversation is not treated as confirmation.

## Optional nearby professional finder

After a confirmed summary, report, or appointment-preparation output, the agent can offer to find potentially suitable healthcare professionals nearby. It does not search automatically. The user confirms the professional category, provides only an approximate area such as a city or postal code, and chooses any practical preferences that matter. Exact home addresses are not required, and device-derived location is used only with separate permission.

Search uses live web, business, maps, browser, registry, or location tools supplied by the host environment. The bundled Python scripts perform no network requests. Queries contain only the specialty, approximate location, and selected preferences—not the health history, medications, documents, photographs, identifiers, or consultation brief.

The workflow prioritizes official professional registries, public health-service directories, official clinic or hospital pages, and official insurer directories. It records sources and check times, merges clear duplicates, preserves conflicting telephone or address data, and ranks practical fit using explained factors such as specialty match, verified registration, distance, insurance, language, accessibility, and booking information. Reviews remain a secondary signal and are not proof of clinical quality.

Results never claim to identify the objectively best clinician and do not imply endorsement. When no live search tool is available, the agent says so and provides minimized manual search terms instead of inventing listings. See [docs/provider-finder.md](docs/provider-finder.md).

## Provenance

Every important statement supports one source type:

- `patient_reported`
- `caregiver_reported`
- `patient_uploaded`
- `document_extracted`
- `clinician_confirmed`
- `ai_organized`
- `unknown`

Verification is recorded separately as `verified_from_document`, `confirmed_by_user`, `reported_not_verified`, `inferred_for_discussion`, `not_reviewed`, or `unknown`. Confidence describes extraction/source clarity only; it is never a probability of disease.

## Photographs and documents

Only user-supplied images may be included. Export copies can be orientation-corrected, proportionally resized, compressed, and stripped of unnecessary EXIF metadata without changing originals or cropping the clinical area. Captions include date status, subject/side, patient description, source, verification, and “Not clinically interpreted.” The workflow warns about faces, labels, record numbers, QR codes, barcodes, screens, and contextual identifiers and offers exclusion or a privacy-reduced copy.

The project does not add generic anatomy drawings, body silhouettes, symptom maps, generated clinical evidence, or fake before-and-after images. An anatomical diagram is considered only after an explicit request and confirmation of marked locations.

For medical documents, the skill distinguishes written content from recollection, preserves qualifiers and negation, records type/date/page when feasible, and summarizes a supplied written radiology report without interpreting raw scans. Missing findings are never converted into normal results.

## Outputs

- `structured-history.json` — canonical validated record
- `consultation-brief.md` — portable text version
- `consultation-brief.html` — semantic, print-ready source
- `consultation-brief.pdf` — A4 clinician-reading document
- `consultation-brief.docx` — editable Word document

Optional, time-sensitive provider search is exported separately:

- `nearby-provider-options.json` — validated search criteria, results, sources, warnings, and timestamps
- `nearby-provider-options.md` — portable comparison
- `nearby-provider-options.html` — call, website, booking, and directions links
- `nearby-provider-options.pdf` — printable provider cards with visible phone numbers
- `nearby-provider-options.docx` — editable provider comparison

The PDF first page is designed for a 30–60 second scan: status, clinician-review note, intended consultation, date, language, disclaimer, reason, executive summary, functional impact, priorities, and only important warnings. Later pages contain only relevant sections, clear tables, provenance, questions, and selected images. Page numbers and restrained navy/teal styling remain readable in black and white.

The DOCX contains the same source data with real headings, editable tables and captions, proportional inline images, page breaks, header/footer, a page-number field, and a blank **Clinician Notes** section. It does not imply that a clinician reviewed the report.

## Installation

### Clone

```bash
git clone https://github.com/lucasterres/consultation-clarity-agent-skill.git
cd consultation-clarity-agent-skill
```

### User-level: Linux and macOS

Install for both clients:

```bash
./install.sh all
```

Or one client:

```bash
./install.sh claude
./install.sh codex
```

Destinations:

- Claude Code: `~/.claude/skills/consultation-clarity`
- Codex: `~/.agents/skills/consultation-clarity`

### User-level: Windows PowerShell

```powershell
.\install.ps1 -Target all
```

Or:

```powershell
.\install.ps1 -Target claude
.\install.ps1 -Target codex
```

### Project-level

Linux/macOS:

```bash
./install.sh all --project .
```

PowerShell:

```powershell
.\install.ps1 -Target all -Scope project -ProjectPath .
```

Project destinations are `.claude/skills/consultation-clarity` and `.agents/skills/consultation-clarity`.

## Use

Claude Code can be invoked with `/consultation-clarity`; Codex supports `$consultation-clarity`. Natural-language matching is also supported.

English:

```text
Use Consultation Clarity to organize my recurring symptoms for an appointment. Ask no more than two questions at a time.
```

Portuguese:

```text
Usa o Consultation Clarity para organizar este problema recorrente para a minha consulta. Faz no máximo duas perguntas de cada vez.
```

Spanish:

```text
Usa Consultation Clarity para convertir mis notas en un resumen claro para mi consulta. No inventes datos que falten.
```

French:

```text
Utilise Consultation Clarity pour préparer une chronologie concise de mes symptômes et de leur impact quotidien.
```

German:

```text
Nutze Consultation Clarity, um meine Krankengeschichte für den Arzttermin zu strukturieren. Kennzeichne unbestätigte Angaben.
```

Different interview/report languages:

```text
Interview me in Portuguese, but generate the report in English. Keep all medication and examination names unchanged.
```

Nearby professional finder example:

```text
User: “Help me prepare for an appointment about recurring headaches.”

Agent: [Completes and confirms the consultation brief.]

Agent: “Would you like me to find nearby neurologists or headache clinics?”

User: “Yes. Prioritize options within 15 km that accept my insurance.”

Agent: [Confirms an approximate location, then returns verified nearby options with visible phone numbers, website, booking, directions, sources, and check times.]
```

The provider finder is optional. It does not endorse professionals, guarantee data accuracy or availability, or send the medical report to a search provider.

See [examples/example-prompts.md](examples/example-prompts.md) and the two fully synthetic records in `examples/`.

## Local document generation

Python 3.10 or newer is required for the deterministic tools.

```bash
python -m pip install -e ".[documents]"
python skills/consultation-clarity/scripts/render_report.py \
  examples/synthetic-shoulder-case.json \
  --output-dir build/shoulder-report \
  --pdf --docx --include-images
```

Render the fully synthetic provider fixture:

```bash
python skills/consultation-clarity/scripts/provider_finder.py validate \
  examples/synthetic-provider-options.json
python skills/consultation-clarity/scripts/render_provider_options.py \
  examples/synthetic-provider-options.json \
  --output-dir build/provider-options --pdf --docx
```

Useful options include `--pdf`, `--docx`, `--include-images`, `--exclude-images`, `--max-image-width`, `--image-quality`, `--report-language`, `--template`, `--output-dir`, and `--overwrite`. Invalid records and missing dependencies fail clearly. Existing files are never silently overwritten. Scripts perform no network calls or telemetry.

## Development and tests

```bash
python -m pip install -e ".[dev,documents]"
python -m unittest discover -s tests -v
python skills/consultation-clarity/scripts/check_skill.py skills/consultation-clarity
python skills/consultation-clarity/scripts/validate_record.py examples/synthetic-headache-case.json
python skills/consultation-clarity/scripts/validate_record.py examples/synthetic-shoulder-case.json
python skills/consultation-clarity/scripts/provider_finder.py validate examples/synthetic-provider-options.json
```

GitHub Actions installs document dependencies, validates the skill, both consultation records, and the provider fixture, runs all tests, renders every PDF/DOCX/HTML/Markdown/JSON output, and verifies non-empty files with read-only repository permissions.

## Privacy and safety

The skill has no required backend, telemetry, analytics, automatic upload, sharing, or report publication. The host AI platform may still process prompts and files, and its privacy policies apply. Avoid unnecessary identifiers. Automated anonymization and identifier review are imperfect and require manual review. Prefer appropriate secure healthcare channels for real reports.

Provider search requires affirmative consent and uses the least precise useful location. Provider options are separate from the permanent medical history by default. Public contact details, professional registration, availability, insurance network status, and travel estimates can change and must be confirmed directly.

Potentially life-threatening symptoms interrupt routine intake. The urgent-warning reference is non-exhaustive, non-diagnostic, not proof of safety, and not a replacement for local emergency assessment. Formal healthcare deployment requires additional legal, privacy, security, clinical, accessibility, and regulatory assessment.

Read [PRIVACY.md](PRIVACY.md), [SECURITY.md](SECURITY.md), [DISCLAIMER.md](DISCLAIMER.md), and [docs/safety-model.md](docs/safety-model.md).

## Project documentation

- [Product vision](docs/product-vision.md)
- [How it works](docs/how-it-works.md)
- [Architecture](docs/architecture.md)
- [Safety model](docs/safety-model.md)
- [Document generation](docs/document-generation.md)
- [Image handling](docs/image-handling.md)
- [Multilingual design](docs/multilingual-design.md)
- [Evaluation plan](docs/evaluation-plan.md)
- [Nearby professional finder](docs/provider-finder.md)
- [Roadmap](ROADMAP.md)
- [Contributing](CONTRIBUTING.md)

## Contributing and license

Contributions are welcome when they use synthetic data, preserve safety and provenance boundaries, and include tests. See [CONTRIBUTING.md](CONTRIBUTING.md) and [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).

Licensed under the [Apache License 2.0](LICENSE).

Repository: https://github.com/lucasterres/consultation-clarity-agent-skill
