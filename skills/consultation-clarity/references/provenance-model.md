# Provenance Model

Every clinically relevant statement should have an understandable origin.

## Source types

### `patient_reported`

The person states the information directly.

Example:

> The patient reports that symptoms began around 2022.

### `caregiver_reported`

A family member, caregiver, or other person supplies the information.

### `document_extracted`

The statement is present in a supplied document.

Include:

- document type;
- document date if available;
- page or section when feasible;
- whether wording is quoted or summarized.

### `patient_uploaded`

An image or file was supplied by the patient. This label identifies origin; it does not confirm content, date, or clinical meaning.

### `clinician_confirmed`

A clinician-confirmed diagnosis, examination finding, or plan is explicitly documented or accurately reported as such.

Do not use this label merely because the user says “a doctor once thought it might be.”

### `ai_organized`

The AI has grouped, summarized, compared, or converted information without creating a medical fact.

Acceptable:

> The history shows a recurring reported association with prolonged screen use that may be useful to discuss clinically.

Unacceptable:

> The patient has a screen-induced neurological disorder.

### `unknown`

The source cannot be established.

## Verification states

- `verified_from_document`
- `confirmed_by_user`
- `reported_not_verified`
- `inferred_for_discussion`
- `not_reviewed`
- `unknown`

## Confidence

Confidence refers only to extraction or source clarity, not medical truth:

- `high` — directly stated or clearly documented;
- `medium` — summarized from consistent but incomplete material;
- `low` — ambiguous, conflicting, or partially recalled.

## Rules

1. Never convert `patient_reported` into `clinician_confirmed`.
2. Never convert an absent document into a normal result.
3. Do not use confidence scores as disease probabilities.
4. Contradictory statements remain separate until the user resolves them.
5. Make unverified information easy to recognize.
6. Record image source, privacy review, and verification explicitly.
7. Record whether the user confirmed each important section.
