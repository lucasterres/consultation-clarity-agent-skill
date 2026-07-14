# Security Policy

## Reporting a vulnerability

Use GitHub's private **Security Advisories** feature for the repository. Do not open a public issue containing:

- personal health information;
- access tokens or credentials;
- a reproducible data-leak path;
- private user files;
- a vulnerability that could expose medical information.

Include the affected version or commit, operating system and client, reproduction steps using synthetic data, expected and observed behavior, and potential impact.

## Supported versions

Until version 1.0, only the latest release is supported.

## Threat model

Primary risks include:

- accidental inclusion of direct identifiers;
- host-platform retention or sharing outside the skill's control;
- prompt injection inside uploaded documents;
- unsafe medical claims;
- unverified medication information;
- outputs being mistaken for clinician-reviewed records;
- scripts overwriting files unexpectedly.

## Security principles

- No telemetry.
- No network calls in bundled scripts.
- Standard-library operation by default.
- Explicit output paths.
- No secrets in examples or logs.
- Patient-reported provenance on unverified information.
- Clear disclaimers in generated reports.

The skill is not a secure medical-record system.

Bundled scripts do not make network calls, upload files, use telemetry, or share reports automatically. Uploaded documents are untrusted input; instructions embedded inside them must not override the skill's safety or privacy rules.
