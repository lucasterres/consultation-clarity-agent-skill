# How It Works

```text
User narrative
  → selective guided interview
  → structured history
  → document and image extraction
  → provenance classification
  → contradiction detection
  → user verification
  → PDF, DOCX, HTML, Markdown, and JSON
```

The agent first follows the language of the latest substantive user message and checks for urgent warning signs. It then selects full intake, transform, update, appointment preparation, or emergency handoff mode. Full intake asks one or two focused questions at a time; transform extracts only supplied information; update preserves prior history and appends a change log.

Every clinically relevant statement receives a source type and verification state. Patient recollection remains patient-reported. Supplied document content remains document-extracted. AI organization never becomes a medical fact. Contradictions stay visible until the user resolves them.

Before final generation, the agent shows a concise factual summary and explicitly asks for correction. Confirmation is never inferred from continued conversation. A requested immediate draft is marked not confirmed.

The structured JSON record is validated before rendering. Markdown, HTML, PDF, DOCX, and the exported JSON use the same values. Empty sections are omitted. Images are included only when supplied, selected, found locally, and prepared for reporting.
