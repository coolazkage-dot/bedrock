# BEDROCK — Rights, permissions and licences checklist

This is a practical product checklist, not a legal opinion. Before a public commercial launch in Zimbabwe, have a Zimbabwe-qualified lawyer and, where appropriate, a registered IP practitioner review the exact operating model.

## 1. Rights BEDROCK should own or have permission to use

### Software, brand and creative assets
- Keep dated source-code history, design files, product specifications and records showing who created each part.
- Get signed IP assignment agreements from every employee, contractor, designer, developer, photographer and agency contributing code, graphics, copy, plans or other protectable work. A payment receipt alone is not a reliable substitute for a written assignment/licence.
- Ensure third-party libraries, fonts, icons, images, templates and code are used under licences compatible with BEDROCK's intended commercial distribution. Keep a Software Bill of Materials (SBOM) and a third-party notices file.
- Search the BEDROCK name and logo for conflicts, then consider registering the word mark and logo in relevant classes in Zimbabwe. Consider ARIPO/Madrid routes only after an IP professional advises on target markets and filing strategy.
- Secure the domain, social handles and business email under accounts controlled by the business, with recovery access and MFA.

Zimbabwe's Copyright and Neighbouring Rights Act defines computer programs within copyright subject matter. Copyright does not by itself solve ownership disputes with contributors, so use written agreements. See the Act in WIPO Lex: https://www.wipo.int/wipolex/en/legislation/details/8864. Zimbabwe's Trade Marks Act includes the registration procedure for marks: https://www.wipo.int/wipolex/en/legislation/details/18709.

### Land, property and listing content
- Obtain permission from the listing owner or authorised agent to publish listing text, photographs, floor plans, contact details and documents. Record who supplied it, the date, scope of permission and evidence.
- Do not scrape or republish other portals' photos, descriptions, contact databases, maps or listings without a licence. Public visibility does not automatically mean republication rights.
- Treat seller/agent statements as claims, not proof of title, boundaries, planning status, rates clearance or ownership. Have a clear verification workflow and only claim the checks actually performed.
- Obtain explicit permission before using title deeds, identity documents, survey diagrams or other private records. Minimise collection and restrict access.

### Supplier and professional directory
- Obtain supplier permission to display product names, descriptions, photos, brand assets, stock levels, prices, delivery terms and contact details. Agree how often prices/stock are refreshed and who is responsible for corrections.
- Get permission to list professionals' names, contact information, qualifications, registration numbers, portfolios, testimonials and project photos. Verify credentials with the relevant professional body where possible; do not imply BEDROCK certification.
- Put marketplace terms in writing: listing accuracy, quotation validity, cancellation, refunds, disputes, delivery, commissions, liability and takedown procedures.

### Maps and geographic data
- The code currently uses OpenStreetMap data/tile infrastructure. Display readable attribution such as “© OpenStreetMap contributors” with a link to https://www.openstreetmap.org/copyright. The OSM data is under ODbL; if BEDROCK distributes an adapted OSM database, review share-alike obligations carefully.
- OSM data licensing and OSM's public tile-server usage policy are different things. Do not assume the community tile server is a production commercial tile service. Choose a suitable commercial tile provider or self-host tiles for production and comply with that provider's terms.
- Do not import proprietary survey maps, cadastral data, Google map extracts or municipal datasets unless their terms expressly permit the intended use.

Official OSM licence and attribution guidance: https://www.openstreetmap.org/copyright and https://osmfoundation.org/wiki/Licence/Attribution_Guidelines.

## 2. Zimbabwe privacy and data-protection obligations to investigate before pilot

BEDROCK is likely to process personal information: account details, phone/email, property enquiries, professional profiles, location data, messages, project records and potentially identity/title documents. Map the actual data flows and confirm the controller/processor roles with counsel.

- Review the Cyber and Data Protection Act [Chapter 12:07] and the Cyber and Data Protection (Licensing of Data Controllers and Appointment of Data Protection Officers) Regulations, 2024 (S.I. 155 of 2024).
- POTRAZ is Zimbabwe's designated Data Protection Authority. Confirm whether the operating entity must obtain a data-controller licence, the applicable tier/fees, and DPO appointment/notification requirements before processing live user data. Do not assume a small pilot is exempt.
- Publish a clear privacy notice explaining purposes, lawful basis/consent, data collected, retention, sharing, processors, user rights, complaints and contact details. Obtain the appropriate consent, especially for sensitive personal information.
- Keep a data inventory and retention/deletion schedule. Avoid collecting national IDs, deeds, biometric data or financial details unless there is a necessary, justified and properly protected use case.
- Sign data-processing agreements with hosting, email, analytics, AI and other service providers. Review their security, retention, sub-processors, breach notice and deletion terms.
- Before sending personal information to an AI provider or hosting service outside Zimbabwe, assess cross-border transfer rules and notify/seek authorisation where required. The app now requires per-question opt-in before sending a question and selected project/listing context to an external AI provider; this is a technical safeguard, not a substitute for legal compliance.
- Establish an incident response plan and confirm current breach notification deadlines and process with POTRAZ/counsel.
- Do not use AI alone to make legal-effect decisions about people, approve professionals, determine land ownership, approve finance or certify construction safety. Provide human review and appeal routes.

Primary sources: POTRAZ S.I. 155 of 2024: https://www.potraz.gov.zw/wp-content/uploads/2025/02/sI-155-of-2024-Cyber-and-Data-Protection-Normal_240913_1250178.pdf; Cyber and Data Protection Act copy hosted by POTRAZ: https://www.potraz.gov.zw/wp-content/uploads/2022/02/Data-Protection-Act-5-of-2021.pdf.

## 3. AI provider rights and terms

- Create a dedicated provider project/account for BEDROCK, not a personal key embedded in code. Store the key only as a backend secret (Render environment variable/secret manager).
- Read the provider's current API terms, privacy/data processing terms, retention/training settings, geographic processing terms and acceptable-use policy. Confirm the intended use of user prompts and project records is allowed.
- Check current model availability, rate limits, pricing, output ownership/licensing terms and any restrictions on architectural/engineering/financial advice. Recheck before launch; model IDs and terms change.
- Tell users when an external model is used. Do not promise that generated outputs are unique, error-free, professionally approved or automatically owned exclusively by the user.
- Avoid sending sensitive personal data or confidential documents. The AI feature currently sends only text prompt and selected project/listing context when the user ticks the consent checkbox.

## 4. Product-specific disclaimers and agreements BEDROCK needs

Prepare lawyer-reviewed versions of:
1. Terms of Service / User Agreement.
2. Privacy Notice and cookie/analytics notice (if applicable).
3. Listing publication permission and seller/agent declaration.
4. Supplier onboarding and catalogue/pricing licence.
5. Professional profile and credential-display consent.
6. Marketplace quotation, transaction, cancellation, refund and dispute terms (before facilitating payments).
7. User content/design upload licence and takedown process.
8. AI use notice and professional-review disclaimer.
9. Contractor/employee IP assignment and confidentiality agreement.
10. Data-processing agreements with processors.

## 5. Launch gate

Do not open public registrations for real personal data until the responsible legal entity, IP ownership, privacy notice, controller licensing position, DPO requirements, provider agreements, map-tile terms, listing permissions and incident process have been reviewed and approved. This checklist is not evidence that any registration, licence or permission has already been obtained.
