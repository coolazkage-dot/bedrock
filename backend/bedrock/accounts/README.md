# backend/accounts: the account system
Added on top of `app.py` without replacing it. `app.py` calls `install(app)` at its bottom and has four small hooks (register, login, /me, token check).

| File | What it does |
|---|---|
| `constants.py` | The 14 account types, provinces, countries, time zones, options. Edit lists HERE. Sent to the pages by `GET /meta/options`. |
| `validators.py` | Small field checks. Errors come back as `{"field","message"}` so pages can show them beside the field. |
| `models.py` | New tables (profiles, roles, preferences, notifications, professional profile, onboarding, revoked tokens, support, password resets). |
| `service.py` | Creates missing rows for older accounts, builds `/me`, role sync, the full registration. |
| `routes_profile.py` | `/users/profile`, `/users/roles`, `/users/public/{username}` |
| `routes_settings.py` | `/users/preferences`, `/users/notifications` |
| `routes_pro.py` | `/users/professional-profile`, `/users/onboarding[/kind]` |
| `routes_account.py` | `/auth/logout`, `/users/account[...]`, `/users/support`, `/admin/support` |
| `routes_reset.py` | `/auth/forgot-password`, `/auth/reset-password` (link printed in the server console, no email yet) |
| `routes_meta.py` | `/meta/options` |

Test: `cd backend ; pytest` (existing + `tests/test_accounts.py`).
