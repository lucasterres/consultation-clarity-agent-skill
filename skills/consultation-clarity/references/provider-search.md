# Nearby Healthcare Professional Search

Use this optional workflow only with the user's consent. It helps compare practical nearby options; it does not diagnose, refer, endorse, certify, or determine the objectively “best” clinician.

## When to offer it

Offer once, in the user's current language, after a confirmed summary, report generation, or appointment-preparation output:

> Your consultation brief is ready. Would you like me to find relevant healthcare professionals near you?

Also use this workflow when the user explicitly asks for a doctor, clinic, specialist, or health service. Do not interrupt an unfinished routine intake repeatedly. Do not search merely because a report names an intended specialty.

## Urgent exception

Potentially life-threatening symptoms always trigger the urgent workflow first. Do not make a routine specialist list appear to be an alternative to immediate assessment. When appropriate, search only for official emergency services, emergency departments, or urgent-care information after giving the urgent recommendation. Never guess an emergency number or facility.

## Consent and minimum necessary location

Before any live search:

1. Obtain affirmative consent to search. Silence or continued conversation is not consent.
2. Confirm the professional category or specialty.
3. Ask for the least precise useful location: city, municipality, neighbourhood, postal code, or approximate area. Never require a home address.
4. If device-derived location is available, request separate permission before using it. Prefer approximate location and do not retain precise coordinates by default.
5. Ask one compact optional preference question, such as priority among distance, availability, public/private care, insurance, language, accessibility, age group, telemedicine, or travel mode. Do not require every preference.

Suggested location question, translated to the user's language:

> To search nearby, you can share your city or postal code. If your device supports location sharing, you may also choose to share your approximate location.

Do not save location in the clinical history or consultation brief unless the user explicitly requests it. Keep provider options in a separate record.

## Specialty selection without diagnosis

Suggestions must follow the user's stated consultation goal, not an asserted disease. Say that categories “may be relevant to the stated goal” or have a “listed specialty that matches the consultation goal.” When the category is unclear, say so and offer a general practitioner or primary-care search as one option.

The user may accept a suggestion, choose another category, search multiple categories, or ask for the differences. Do not invent referral or insurance requirements. Verify country-specific rules through an official source before mentioning them.

## Inspect tools before searching

Use the best host-provided capability available:

1. Business/maps search for discovery, distance, travel time, and public contact metadata.
2. General web/browser search for discovery followed by official-page verification.
3. Location tools only after explicit permission for device-derived location.
4. Official APIs exposed by the host when their use is authorized.

Bundled local scripts must not make network calls. Do not bypass access controls, violate website terms, or scrape restricted pages.

If no live search tool is available, say, translated when needed:

> This environment does not currently provide live web or business search, so I cannot verify nearby professionals or telephone numbers. I can still create precise search terms and a checklist for finding them.

Then provide manual queries containing only specialty, approximate location, and selected practical preferences.
Do not fabricate listings, telephone numbers, addresses, opening hours, websites, or booking links.

## Query minimization

A provider query may contain only:

- confirmed specialty or professional category;
- approximate location;
- explicitly selected practical preferences.

Never send the user's name, full medical narrative, symptoms beyond a generic chosen specialty, medications, documents, photographs, report text, identifiers, or exact home address to a search provider. A safe query resembles `neurologist Almada Portugal Portuguese insurance-name`; it does not contain the consultation brief.

## Source hierarchy

Prefer and label sources in this order:

1. Official professional registry.
2. Official public health-service, clinic, or hospital page.
3. Official insurer directory for network questions.
4. Professional association directory.
5. Reputable healthcare appointment platform.
6. Business/maps listing.
7. Other public source with a clear warning.

Not every jurisdiction has a searchable registry. Never imply that registration was checked when it was not. Use the relevant country's registry for the profession, and verify country/profession scope before relying on it.

## Verification and freshness

For each result, attempt to confirm the public name, listed specialty, current practice location, address, telephone, website, booking link, hours, and professional registration when available. Prefer an official clinic, hospital, registry, professional, insurer, or health-service page. Cross-check telephone and address with a second independent source when practical.

Record every source with its URL, category, and the exact current-session check timestamp. “Checked today” describes access time, not publication time. Recheck old results when live search is available. Exclude a provider verified as closed or inactive. Include uncertain status only with a warning.

Use only these supported verification labels:

- `verified_on_official_site`
- `verified_in_professional_registry`
- `verified_across_multiple_sources`
- `business_listing_only`
- `conflicting_information`
- `not_fully_verified`

If sources conflict, preserve both details in `data_warnings`, prefer the clearly identified official source for display, mark `conflicting_information`, and tell the user to confirm before calling or travelling. Do not invent missing contact details.

## Deduplication

Merge records that clearly refer to the same professional at the same clinic/location. Preserve all useful sources. Keep distinct locations separate when a professional practices at multiple sites. If identity or location is uncertain, do not merge silently.

## Transparent ranking

Return about three to eight useful options by default. Explain the comparison factors. Order primarily by:

1. listed specialty match;
2. verified professional registration where available;
3. distance or travel time;
4. user-selected practical preferences;
5. current booking information;
6. insurance, language, and accessibility matches;
7. completeness of an official professional profile.

Reviews are a secondary discovery signal, never proof of clinical quality. Do not let a small number of perfect ratings dominate. Do not promote sponsored listings; label sponsorship clearly. Never use “best doctor,” guarantee an outcome, or imply Consultation Clarity endorsement. If asked for “the best,” explain briefly that public search cannot objectively determine the best clinician for an individual and compare practical fit instead.

## Present each option

Show:

- professional or clinic name;
- profession and listed specialty;
- clinic/hospital;
- approximate distance or travel time with mode;
- full public practice address;
- complete visible telephone number and `tel:` action where supported;
- official website, booking link, directions link, and hours when available;
- languages, insurance, and accessibility when available;
- registration status and registry name when available;
- concise match reasons;
- verification label, warnings, sources, and check time;
- a visible sponsored label if applicable.

Do not hide a phone number behind an icon. State when data is unavailable. Network status, coverage, price, referral rules, availability, distance, and travel time may change and must be confirmed.

## Call script

Offer a short script in the user's language. Include only the requested specialty, appointment type, selected insurance/public-private preference, and timing if useful. Do not repeat symptoms, medication, images, diagnoses, or identifiers. Example structure:

> Hello. I would like to book an appointment with a [specialty]. I have a concise consultation brief. Could you tell me which professional would be appropriate for this type of appointment and the earliest availability?

## Separate export

Ask whether the user wants an export. Store validated results separately by default:

- `nearby-provider-options.json`
- `nearby-provider-options.md`
- `nearby-provider-options.html`
- `nearby-provider-options.pdf`
- `nearby-provider-options.docx`

Use `provider-options.schema.json` and `render_provider_options.py`. Do not silently overwrite files. A main consultation-brief appendix is allowed only on explicit request and must say:

> Provider information was checked on [date and time] and may change. Confirm contact details and availability directly with the provider.

Every provider export must include:

> Consultation Clarity does not endorse or certify the professionals listed. Results are based on publicly available information and the preferences selected by the user. Information may change and should be confirmed directly with the provider.

Translate this disclaimer and the freshness note faithfully into the report language while preserving their meaning. Store the translated presentation strings in the provider-options record when the local renderer does not bundle that language.
