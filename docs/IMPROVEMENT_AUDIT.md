# BEDROCK improvement pass — 18 December 2026

## Changes made in this revision

1. **Safer password verification:** malformed or corrupted stored password hashes now fail closed (`False`) rather than raising an exception that could become a server error. Verification checks the encoded salt and digest lengths and uses constant-time digest comparison.
2. **Password input handling:** password hashing explicitly requires a string and encodes UTF-8 consistently. Existing scrypt parameters and stored hash format are preserved, so valid existing accounts remain compatible.
3. **CORS configuration cleanup:** configured origins are trimmed and empty entries discarded. This avoids accidental mismatches caused by whitespace in comma-separated environment settings.
4. **Repository hygiene:** added a root `.gitignore` for Python caches, virtual environments, environment secrets, local databases, generated uploads, editor files and future frontend build artifacts. `.env.example` remains trackable.
5. **Run documentation:** added exact Windows PowerShell setup and run commands, including the stable JWT secret requirement; clarified that some landing/dashboard interactions remain simulated; corrected the test count.
6. **Regression test:** added coverage proving malformed password hashes are rejected safely.

## Verification performed

- Backend tests: **50 passed**, 8 deprecation warnings.
- Python compile check: `python -m compileall -q bedrock` passed.
- JavaScript syntax: all **99** frontend JavaScript modules passed Node's module syntax check.
- Relative JavaScript imports: **0 missing** imports detected.

## Important limitations not solved by this pass

- This is still a prototype. A passing test suite does not mean production readiness.
- No browser-based visual or accessibility review was performed.
- No real external AI provider was called; provider integration was previously tested with mocks.
- Supplier products/prices and property listings may be demo or user-submitted data; they are not a live verified Zimbabwe market feed.
- The Architect model is a parametric concept tool, not BIM/CAD and not a substitute for a registered architect or engineer. Cost outputs are preliminary, not certified Bills of Quantities.
- Real cadastral boundaries, ownership/title checks, professional registration checks, document storage/review UI, payments, and construction proof/finance/maintenance workflows remain incomplete or require real-world integrations.
- Password reset delivery is not a production email service. Review the account reset module before exposing it publicly.
- Additive schema migration is present, but back up any existing database before upgrading.

## Recommended next development stage

1. Run the app locally and perform the manual checklist in `VALIDATION_AND_VERIFICATION.md`.
2. Fix any browser/mobile issues discovered in real use.
3. Choose one complete customer journey (signup → project brief → land search → design → preliminary estimate → supplier enquiry) and make it work end-to-end with clearly labelled demo data.
4. Pilot with a small number of real users and consenting suppliers before investing in wider integrations.

## Database and application security update — 18 December 2026

- Added an opt-in SQLCipher-backed encrypted SQLite engine. When selected, startup fails closed if the SQLCipher driver/key is missing or the database cannot be decrypted; it does not silently fall back to plaintext SQLite.
- Added `backend/scripts/encrypt_sqlite_database.py` to convert an existing plaintext SQLite database into a new encrypted database without overwriting the source.
- Added production configuration checks: a stable `BEDROCK_JWT_SECRET` of at least 32 characters is mandatory, and production SQLite requires SQLCipher. PostgreSQL encryption remains the responsibility of the managed database provider and its storage/backup configuration.
- Enabled SQLite foreign-key enforcement and added baseline HTTP security headers. CORS methods and headers are now explicitly limited.
- Added configuration documentation and a separate database encryption key setting. The database key must not be the JWT signing secret and must be backed up securely outside the repository.

### Important operational notes

- Existing `bedrock.db` files remain plaintext until explicitly converted. Do not turn SQLCipher on against an existing plaintext file; first make a separate backup, run the conversion script, and point `BEDROCK_DB_URL` to the encrypted output.
- Losing `BEDROCK_DB_ENCRYPTION_KEY` means losing access to the encrypted database. Store it in a password manager or deployment secret manager; never commit it or put it in frontend JavaScript.
- SQLCipher protects the SQLite database file at rest. It does not encrypt exported CSV/PDF files, uploaded files, logs, backups, browser storage, or data in memory. Those need separate controls.
- For hosted PostgreSQL, use provider-managed encryption at rest, encrypted backups, TLS connections, restricted network access, and least-privilege database credentials. SQLCipher is not a PostgreSQL encryption layer.
- This is a security improvement, not a production security certification. A full threat model, dependency audit, rate limiting, reset-email hardening, secrets rotation, and penetration testing remain necessary.
