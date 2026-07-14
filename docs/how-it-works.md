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
  → optional consent-based nearby provider search
  → separately validated provider options
```

The agent first follows the language of the latest substantive user message and checks for urgent warning signs. It then selects full intake, transform, update, appointment preparation, or emergency handoff mode. Full intake asks one or two focused questions at a time; transform extracts only supplied information; update preserves prior history and appends a change log.

Every clinically relevant statement receives a source type and verification state. Patient recollection remains patient-reported. Supplied document content remains document-extracted. AI organization never becomes a medical fact. Contradictions stay visible until the user resolves them.

Before final generation, the agent shows a concise factual summary and explicitly asks for correction. Confirmation is never inferred from continued conversation. A requested immediate draft is marked not confirmed.

The structured JSON record is validated before rendering. Markdown, HTML, PDF, DOCX, and the exported JSON use the same values. Empty sections are omitted. Images are included only when supplied, selected, found locally, and prepared for reporting.

After the brief is confirmed or generated, the agent may offer the optional nearby provider finder once. It obtains affirmative consent, confirms a professional category, requests only an approximate area, and collects only useful practical preferences. Host-provided search or maps tools discover current public listings; official registries, health services, clinics, hospitals, and insurer directories are preferred for verification.

The search query excludes the medical narrative, medications, documents, photographs, identifiers, and report text. Results are deduplicated, checked for conflicting contact data, ranked by explained practical-fit factors, and timestamped. They are exported separately as `nearby-provider-options.*` so rapidly changing business information does not become part of the permanent medical history. See [provider-finder.md](provider-finder.md).
