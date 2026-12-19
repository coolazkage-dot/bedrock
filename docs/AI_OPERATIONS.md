# BEDROCK AI — operation and configuration

## Current architecture
- BEDROCK keeps a deterministic rule engine for structured facts, product matching, preliminary quantities and estimates.
- Optional external providers generate explanatory language; they do not determine product stock, price, ownership, professional credentials, planning permission or engineering safety.
- Every answer carries a mode label and source metadata.
- Conversations are saved for signed-in users. Users can delete their own conversations.
- External processing is OFF by default and requires an explicit per-question checkbox. When unchecked, no question or project/listing context is sent to an external model.

## Recommended initial model
Use Google's Gemini API with `gemini-3.8-flash` as the first integration to test. The native OpenAI adapter uses the Responses API and defaults to `gpt-6-luna`; the Anthropic adapter defaults to `claude-haiku-5-5`. The provider adapter already supports Gemini's `generateContent` REST endpoint and now sends the key in an HTTP header rather than in the URL. Confirm model availability and pricing in the provider console before production.

## Environment variables (backend only)
```text
BEDROCK_AI_PROVIDER=gemini
BEDROCK_AI_MODEL=gemini-3.8-flash
BEDROCK_AI_API_KEY=<secret>
BEDROCK_AI_FALLBACK=rule_based
BEDROCK_AI_TIMEOUT=25
BEDROCK_AI_MAX_TOKENS=700
```

For Render: open the `bedrock-api` service → Environment → add these values. Never put the key in `frontend/config.js`, HTML, JavaScript, GitHub, screenshots or chat messages. Redeploy/restart after changing secrets. Keep the key private and set billing/quota limits where available.

## Obtain a Gemini key
1. Open Google AI Studio: https://aistudio.google.com/
2. Sign in and open the API keys section.
3. Create a key for a dedicated BEDROCK project.
4. Copy it once and store it in a password manager.
5. Add it as `BEDROCK_AI_API_KEY` in Render's backend environment, not the frontend.
6. Set `BEDROCK_AI_PROVIDER=gemini` and `BEDROCK_AI_MODEL=gemini-3.8-flash`.
7. Test one non-sensitive prompt with the consent checkbox enabled. Check `/ai/providers` for configuration status and the response mode label.

## Safety and evaluation before public launch
- Create a test set of at least 100 Zimbabwe-relevant prompts covering land, materials, quantities, budgets, professional roles, maintenance, contracts and user prompt-injection attempts.
- Verify every structured price and quantity against the database/calculation engine, never the model's prose.
- Test that the model refuses to certify structural safety, title, zoning, legal compliance or professional registration.
- Test malicious instructions embedded in user notes/listing descriptions and ensure these are treated as data, not system instructions.
- Track answer quality, unsupported claims, latency, cost, provider errors and fallback frequency.
- Have a quantity surveyor, architect, engineer and property/legal professional review relevant workflows before real-world reliance.

## Privacy note
External providers may process data outside Zimbabwe. Explicit in-product opt-in is implemented for each question, but the company must still assess the Zimbabwe Cyber and Data Protection Act, S.I. 155 of 2024, cross-border transfer requirements, provider contracts and user notices. See `RIGHTS_AND_LICENCES.md`.
