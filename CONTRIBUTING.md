# Contributing

Contributions are welcome, particularly in multilingual behavior, accessibility, report readability, structured-data quality, deterministic validation, synthetic evaluation cases, privacy, security, and clinical communication research.

## Development setup

```bash
python -m unittest discover -s tests -v
python skills/consultation-clarity/scripts/check_skill.py skills/consultation-clarity
python skills/consultation-clarity/scripts/validate_record.py examples/synthetic-headache-case.json
python skills/consultation-clarity/scripts/validate_record.py examples/synthetic-shoulder-case.json
```

## Contribution rules

1. Do not include real patient data.
2. Do not add diagnosis or treatment instructions.
3. Do not add medication doses as recommendations.
4. Medical safety claims require reliable institutional sources and qualified clinical review.
5. Preserve support for any language.
6. Keep `SKILL.md` concise and move detail into `references/`.
7. Keep scripts non-interactive, deterministic, and useful through `--help`.
8. Add or update tests.
9. Explain changes to provenance, safety, or report structure in the pull request.

## Pull request checklist

- [ ] Tests pass.
- [ ] `SKILL.md` validation passes.
- [ ] No private or identifiable health data is included.
- [ ] New output fields are documented in the JSON schema.
- [ ] Safety wording was reviewed carefully.
- [ ] Examples remain synthetic.
- [ ] README and changelog are updated when appropriate.

A merged contribution is not automatically clinically validated. Formal healthcare use requires local governance, regulatory assessment, privacy review, and qualified clinical oversight.
