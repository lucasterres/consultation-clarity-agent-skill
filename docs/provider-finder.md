# Nearby Healthcare Professional Finder

## Purpose and scope

The optional provider finder reduces the practical work between preparing a consultation brief and contacting a relevant healthcare service. It helps a user choose a professional category, discover nearby public listings, compare practical fit, and obtain call, website, booking, and directions actions.

It does not diagnose, make a referral, endorse or certify a professional, guarantee an outcome, or determine the objectively best clinician for an individual. Results are time-sensitive public information, not clinical advice.

## Consent and offer timing

The agent offers the finder once after a confirmed consultation summary, report generation, or appointment-preparation output. It may also respond to an explicit request for a professional, clinic, specialist, or service. It does not search automatically.

Affirmative consent is required before live search. Continued conversation is not consent. A life-threatening concern interrupts this workflow: urgent advice comes first, and routine appointment results are not presented as an alternative to immediate assessment.

## Location handling

The user may provide a city, municipality, neighbourhood, postal code, or approximate area. An exact home address is not required. Device-derived location is used only when the host supports it and the user grants separate permission. The skill requests the least precise location that can produce useful results and does not retain precise coordinates by default.

Location and provider results remain outside the permanent medical history and consultation brief unless the user explicitly requests an appendix. Search queries do not contain a name, symptom narrative, medication list, document, photograph, identifier, or report text.

## Specialty selection

The agent can suggest categories that may fit the user's stated consultation goal, but it does not turn that suggestion into a diagnosis. The user can accept, replace, or combine categories; choose primary care first; or ask how professional scopes differ. When the right category is unclear, the agent says so. Referral and insurance rules are mentioned only when verified for the relevant country and source.

## Search tools and source hierarchy

Discovery uses capabilities exposed by the host Agent Skills runtime. A maps or business tool can support nearby discovery and routing. General web search can discover candidates that are then checked against official pages. Location tools require consent. The bundled Python scripts make no network calls.

Sources are prioritized as follows:

1. official professional registry;
2. official public health-service, clinic, or hospital website;
3. official insurer directory;
4. professional association directory;
5. reputable healthcare appointment platform;
6. business or maps listing;
7. another public source, clearly labelled.

Not every profession or jurisdiction has a public registry. `verified_in_professional_registry` is used only when a relevant registry record was actually checked.

## Verification and conflicts

Each result carries at least one source and a current-session check timestamp. The workflow attempts to confirm the public name, listed specialty, current practice location, address, telephone, website, booking link, hours, and registration. Address and telephone are cross-checked with two independent sources when practical.

Official information is preferred when sources conflict, but the disagreement is not hidden. The result is marked `conflicting_information`, both details are described in `data_warnings`, and the user is told to confirm before calling or travelling. Missing values stay missing; the agent never invents them.

Supported verification labels are:

- `verified_on_official_site`
- `verified_in_professional_registry`
- `verified_across_multiple_sources`
- `business_listing_only`
- `conflicting_information`
- `not_fully_verified`

## Duplicate handling

Listings are merged when they clearly represent the same professional and clinic/location. Sources from a registry, clinic, appointment platform, and maps listing can therefore support one result. Separate practice locations remain separate when each is relevant. Uncertain identities are not silently merged.

## Transparent ranking

The default result set contains roughly three to eight options. Order is explained using listed specialty match, registration verification when available, estimated distance or travel time, user-selected preferences, current booking information, insurance, language, accessibility, and official profile completeness.

Reviews are secondary discovery signals and not evidence of clinical quality. Price, advertising, luxury presentation, unsupported awards, social followers, and search position do not establish quality. Sponsored results are labelled and receive no sponsorship ranking advantage.

When a user asks for “the best doctor,” the skill reframes this as options that best match stated practical criteria. It does not claim that public search can identify the objectively best clinician for an individual.

## Direct contact actions

HTML output displays the complete public telephone number and a `tel:` link when normalization is unambiguous. It also exposes public website, booking, and directions links. PDF and DOCX show the full phone number rather than relying on an icon. Country codes are added only when the country is known; extensions are preserved.

The optional call script uses the user's language and includes only the specialty, appointment type, timing, and practical preferences needed for the call. It omits health-history detail and identifiers.

## Data model and exports

`provider-options.schema.json` defines:

- consent, timestamp, language, country, and approximate location;
- requested specialties and selected preferences;
- public provider/clinic identity and practice address;
- estimated distance and travel time;
- telephone display, normalized international form, and `tel:` URI;
- website, booking, and directions links;
- hours, language, insurance, accessibility, and registration data;
- transparent match reasons;
- verification state, sponsorship label, sources, warnings, and timestamps.

`provider_finder.py` validates results, builds minimized queries, normalizes telephone numbers, merges clear duplicates, preserves conflicts, prioritizes sources, and calculates an explainable practical-fit order. It performs no search or network request.

The optional `process` command applies deduplication and practical-fit ordering to an already populated, validated local record without overwriting an existing file:

```bash
python skills/consultation-clarity/scripts/provider_finder.py process \
  provider-results-draft.json --output nearby-provider-options.json
```

`render_provider_options.py` generates separate files from the validated record:

- `nearby-provider-options.json`
- `nearby-provider-options.md`
- `nearby-provider-options.html`
- `nearby-provider-options.pdf`
- `nearby-provider-options.docx`

The medical report renderer ignores provider data by default. An appendix is included only by explicit request and carries its own timestamp and change warning.

## Freshness and expiration

Provider data has no fixed universal lifetime. Every result states when it was checked. A source accessed today without a publication date is described as checked today, not published today. Live results from a previous session are rechecked before being presented as current when search tools are available. Verified closed or inactive listings are excluded; uncertain activity is displayed only with a warning.

Telephone numbers, address, hours, availability, insurance network status, price, referral rules, and booking links may change. Users should confirm details and coverage directly before booking or travelling.

## Privacy and limitations

The feature has no bundled provider-search backend. Host-platform processing and privacy policies still apply. Search providers receive only the chosen professional category, approximate location, and explicit practical preferences. Precise coordinates are not stored by default.

The exported disclaimer is:

> Consultation Clarity does not endorse or certify the professionals listed. Results are based on publicly available information and the preferences selected by the user. Information may change and should be confirmed directly with the provider.
