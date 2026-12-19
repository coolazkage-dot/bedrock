# BEDROCK deployment guide (Render)

## What this deployment provides

The included `render.yaml` describes three hosted resources:

1. `bedrock-api`: FastAPI service.
2. `bedrock-web`: static frontend.
3. `bedrock-db`: managed PostgreSQL database.

The blueprint is configured for a single API instance and Singapore region. It uses a managed PostgreSQL connection with TLS required by the SQLAlchemy driver. The provider manages encryption at rest for the database and backups; SQLCipher is only for local SQLite development. The API's interactive OpenAPI docs are disabled in production.

## Before deployment

- Push this project to a GitHub repository you control.
- In Render, create a new Blueprint and select that repository and branch.
- Review the resource plans and estimated costs shown by Render before applying. The database plan is not a free ephemeral database.
- Confirm the generated service names/domains. If you rename either service, update `BEDROCK_CORS_ORIGINS`, `BEDROCK_ALLOWED_HOSTS`, `BEDROCK_FRONTEND_URL`, and `frontend/config.js` to match.
- Add a custom domain only after the initial deployment works; then update the same three environment settings and the frontend API URL.

## First deployment and administrator

1. Apply the Blueprint and wait for the database, API, and static site to become healthy.
2. Visit `https://bedrock-api.onrender.com/health/live` and `/health/ready`. Both should return HTTP 200. The readiness endpoint checks database connectivity.
3. Visit `https://bedrock-web.onrender.com/landing.html` and test registration/login.
4. Create the first administrator from the API service Shell (working directory is `backend`):

   ```bash
   python scripts/create_admin.py admin@your-domain.example
   ```

   Enter a unique password of at least 14 characters. Do not create an administrator through public registration. Keep the credentials in a password manager.
5. Sign in as the administrator and use the admin-only tools as needed. Do not seed demo inventory or property records in a live marketplace unless the demo labels are acceptable.

## Email password resets

Password reset email delivery is disabled until SMTP is configured. Set these secrets in the API service environment:

- `BEDROCK_SMTP_HOST`
- `BEDROCK_SMTP_PORT` (usually 587 for STARTTLS or 465 for SSL)
- `BEDROCK_SMTP_USER`
- `BEDROCK_SMTP_PASSWORD`
- `BEDROCK_SMTP_FROM`
- `BEDROCK_SMTP_STARTTLS=true` for port 587, or `BEDROCK_SMTP_SSL=true` for port 465 (not both)

Also set `BEDROCK_FRONTEND_URL` to the exact public frontend origin. Until SMTP is configured, reset requests return the same generic response but no reset link is issued. The server never prints password-reset tokens in production.

## AI provider configuration

The assistant can operate in labelled rule-based demo mode. To use a real provider, configure the relevant `BEDROCK_AI_PROVIDER` and provider API key only in the API service's secret environment. Never put provider keys in `frontend/config.js`. Review the provider's data-retention terms before sending project or personal data to it.

## Operational checks

- Enable GitHub branch protection and require tests before merging.
- Review Render logs after every deploy. Alert on repeated 5xx responses, failed readiness checks, and database connection failures.
- Configure a verified sender/domain with your email provider before enabling password resets.
- Set backups/retention appropriate to your business and test a restore before onboarding real customers.
- Restrict the Render team and database access to trusted operators only.
- Keep dependencies updated; review security advisories and redeploy regularly.
- Do not expose the database's external connection string publicly. Use the internal connection from the API service.

## Important limitations: not yet a high-assurance production platform

This deployment is suitable for a controlled pilot after the checks above, not an unconditional public launch handling high-value transactions or legally sensitive records. The codebase currently uses `Base.metadata.create_all` plus a small additive migration helper, not Alembic migrations. Keep one API instance until a proper migration workflow and concurrency-safe deployment process are introduced. Login throttling, durable audit trails, centralized monitoring/alerting, automated browser tests, formal security review, data-retention/export workflows, and a tested disaster-recovery plan remain required before scaling. The frontend stores bearer tokens in browser storage; a future security phase should move authentication to secure, HttpOnly, SameSite cookies and review the full cross-site request model.

BEDROCK does not certify land title, structural safety, professional credentials, quantities, or market prices. Human professional review and evidence-backed verification remain necessary.

## Authentication abuse controls

Login attempts are throttled by client IP and a hash of the supplied account identifier; password-reset requests have a stricter per-identifier limit. This limiter is process-local and suitable only for the configured single-worker pilot. It is not a substitute for a shared Redis/Key Value rate limiter, WAF/bot protection, or monitoring. Replace it before adding multiple workers or instances.
