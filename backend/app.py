"""BEDROCK API entry point."""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware

from bedrock.ai import routes as ai_routes
from bedrock.config import ALLOWED_HOSTS, CORS_ORIGINS, IS_PRODUCTION
from bedrock.designs import routes as design_routes
from bedrock.estimation import routes as estimation_routes
from bedrock.land import routes as land_routes
from bedrock.professionals import routes as professional_routes
from bedrock.routers import (account, accounts, admin, auth, dashboard, enquiries,
                             estimates, listings, projects, supply)
from bedrock.database import SessionLocal, check_database
from bedrock.supply.categories import ensure_categories


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Fail startup if the database is unavailable or schema setup fails.
    check_database()
    with SessionLocal() as db:
        ensure_categories(db)
        db.commit()
    yield


app = FastAPI(
    title="BEDROCK API",
    version="1.0.0",
    description="Zimbabwe-first built-environment platform API.",
    docs_url=None if IS_PRODUCTION else "/docs",
    redoc_url=None if IS_PRODUCTION else "/redoc",
    openapi_url=None if IS_PRODUCTION else "/openapi.json",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
    allow_credentials=False,
    max_age=600,
)
if IS_PRODUCTION:
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=ALLOWED_HOSTS)


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        response.headers.setdefault("Content-Security-Policy", "default-src 'none'; frame-ancestors 'none'; base-uri 'none'")
        response.headers.setdefault("Cache-Control", "no-store")
        if IS_PRODUCTION:
            response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
        return response


app.add_middleware(SecurityHeadersMiddleware)


@app.get("/health/live", tags=["health"])
def liveness():
    return {"status": "alive", "service": "bedrock-api"}


@app.get("/health/ready", tags=["health"])
def readiness():
    check_database()
    return {"status": "ready", "database": "connected"}


for module in (auth, account, projects, estimates, listings, dashboard, enquiries, admin):
    app.include_router(module.router)
for router in accounts.routers:
    app.include_router(router)
for router in supply.routers:
    app.include_router(router)
for module in (land_routes, design_routes, estimation_routes, ai_routes, professional_routes):
    app.include_router(module.router)
