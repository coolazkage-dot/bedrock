"""BEDROCK account system: profiles, roles, preferences, onboarding, professional profile, settings, support.

Merged from the full8 build into the modular `bedrock` package. Its tables are
added beside the original tables; the `users` table is unchanged, so older
accounts keep working. See backend/bedrock/accounts/README.md.
"""


def routers():
    """Return the routers to include in the FastAPI app."""
    from .routes_meta import router as meta
    from .routes_profile import router as profile
    from .routes_settings import router as settings
    from .routes_pro import router as pro
    from .routes_account import router as account
    from .routes_reset import router as reset
    return (meta, profile, settings, pro, account, reset)
