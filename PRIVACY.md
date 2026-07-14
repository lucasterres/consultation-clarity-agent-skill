# Privacy

## No project backend

This repository contains instructions, templates, and local helper scripts. It does not include a hosted backend, analytics service, telemetry service, user account system, or medical-record database.

## Host platform processing

Claude Code, Codex, or another Agent Skills client may process prompts, files, and outputs through its own local or cloud infrastructure. The host platform's terms, privacy policy, retention settings, enterprise controls, and data-use settings apply.

Do not assume that data remains on the user's device merely because this skill has no backend.

## Data minimization

The skill instructs users to avoid unnecessary direct identifiers, including:

- full legal name;
- full date of birth;
- home address;
- phone number;
- email address;
- national or tax identifiers;
- insurance number;
- medical-record number.

A clinician may need some identifiers in a real workflow, but they should be added intentionally and handled using an appropriate secure process.

## Anonymizer limitations

`scripts/anonymize_record.py` removes common identifier fields and redacts common email, phone, and URL patterns. It cannot guarantee de-identification. Free text may contain rare diseases, exact dates, place names, workplaces, family relationships, unusual events, or indirect identifiers.

Manual review is required before publishing or sharing a record.

Images may retain indirect identifiers even after obvious text or EXIF metadata is removed. Faces, surroundings, labels, devices, QR codes, barcodes, and timing may remain identifying. Privacy-reduced output must not be described as guaranteed anonymous.

## Sharing

The skill must not send or publish reports without the user's explicit request. Prefer secure healthcare channels for real clinical information.

## Development data

Contributors should use synthetic or properly de-identified test cases. Do not commit real patient records, images, identifiers, access tokens, or private medical documents.

Formal healthcare deployment requires additional legal, privacy, security, clinical, accessibility, data-governance, and regulatory assessment appropriate to the jurisdiction and workflow.
