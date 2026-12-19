# BEDROCK security controls and remaining work

## Controls included in this revision

- Passwords are stored as salted scrypt hashes, not plaintext.
- JWTs use HS256, a configured secret, expiry, token revocation, and password-change invalidation.
- Production refuses to start without an explicit 32+ character JWT secret.
- Production requires managed PostgreSQL and refuses wildcard CORS origins or wildcard trusted hosts.
- PostgreSQL connections use TLS (`sslmode=require`) and a bounded SQLAlchemy connection pool.
- SQLite foreign keys are enabled. SQLCipher is available as an optional local-development add-on and fails closed when enabled without its driver/key.
- Production API docs/OpenAPI endpoints are disabled.
- Trusted-host validation is enabled in production.
- API and static frontend responses include security headers; the frontend uses `no-referrer` to reduce accidental leakage of password-reset URLs.
- Login and password-reset endpoints have process-local throttling.
- Password-reset tokens are random, one-time, time-limited, and only their SHA-256 hashes are stored. SMTP must be configured before a reset token is created or sent; reset tokens are never printed to production logs.
- Administrator accounts are created through an interactive operator script, not public registration.
- CI runs backend tests and frontend JavaScript syntax checks. Render is configured to deploy after CI checks pass.

## Important limitations

These controls are a meaningful baseline, not a security certification. The following work is still required before broad public use:

1. Replace process-local throttling with a shared Redis/Key Value limiter and add bot/WAF controls before using multiple workers or instances.
2. Replace `create_all` plus additive migrations with Alembic and a reviewed pre-deploy migration process before schema evolution or multi-instance deployments.
3. Move browser bearer tokens from `localStorage`/`sessionStorage` to secure, HttpOnly, SameSite cookies, with CSRF protection and a reviewed cross-origin design.
4. Add durable security/audit events for administrator actions, account changes, data exports, and sensitive project access.
5. Complete an independent penetration test and dependency vulnerability review.
6. Configure and verify SMTP, database backups, point-in-time recovery where available, and a documented restore drill.
7. Add automated browser tests and manually review registration, login, password reset, account permissions, project isolation, and mobile layouts against the deployed services.
8. Define privacy notices, data retention, deletion/export processes, incident response, and support escalation before collecting real identity/property documents.

## Operational rules

- Keep secrets only in the hosting provider's secret environment. Never commit `.env`, database keys, JWT secrets, AI provider keys, SMTP credentials, or database dumps.
- Use distinct secrets for JWT signing, local SQLCipher, and each external provider.
- Limit administrator accounts and hosting-team membership.
- Never use demo suppliers, prices, property listings, or AI output as verified real-world information.
- Encryption at rest does not protect data from an authorized but compromised application process or database credential. Enforce least privilege and access controls as well.
