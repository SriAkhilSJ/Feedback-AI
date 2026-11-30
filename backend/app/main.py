"""The API application.

Four routers, one error shape, and a health check whose ``database_connected``
comes from a real query rather than from client construction (BR8.1).
"""

import logging
from typing import Any, Dict

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.core.errors import AppError, install_error_handlers
from app.database import check_database_connection, get_database
from app.middleware.body_ceiling import install as install_body_ceiling
from app.routes.auth import router as auth_router
from app.routes.dashboard import router as dashboard_router
from app.routes.feedback import router as feedback_router
from app.routes.public import router as public_router
from app.routes.records import router as records_router
from app.routes.members import router as members_router
from app.routes.reports import router as reports_router
from app.routes.workspaces import router as workspaces_router
from app.services import public_form

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("ai_feedback_intelligence")

API_PREFIX = "/api"


def create_app() -> FastAPI:
    """Build the application; tests call this to get an isolated instance."""
    application = FastAPI(
        title=settings.APP_NAME,
        version=settings.VERSION,
        description="AI feedback intelligence: ingestion, masked analysis, both views.",
        docs_url="/docs",
        redoc_url="/redoc",
    )

    origins = ["*"] if settings.ENVIRONMENT == "development" else settings.allowed_origins
    application.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        # A wildcard origin and credentials cannot both be honoured; the SPA
        # sends its token in a header rather than relying on cookies.
        allow_credentials=origins != ["*"],
        allow_methods=["*"],
        allow_headers=["*"],
        # The public form's 429 carries the wait in Retry-After, and a header is
        # only readable by the page when it is exposed. App-wide, because the
        # middleware is.
        expose_headers=["Retry-After", "Content-Disposition"],
    )

    # Ahead of the routers, and only for the public prefix: FastAPI reads a body
    # before a route or a dependency runs, so a ceiling anywhere else would be too
    # late. See app/middleware/body_ceiling.py.
    install_body_ceiling(application, public_form.PUBLIC_MAX_BODY_KB * 1024)

    install_error_handlers(application)

    application.include_router(auth_router, prefix=API_PREFIX)
    application.include_router(workspaces_router, prefix=API_PREFIX)
    application.include_router(feedback_router, prefix=API_PREFIX)
    application.include_router(dashboard_router, prefix=API_PREFIX)
    application.include_router(public_router, prefix=API_PREFIX)
    application.include_router(records_router, prefix=API_PREFIX)
    application.include_router(members_router, prefix=API_PREFIX)
    application.include_router(reports_router, prefix=API_PREFIX)

    @application.get("/health", tags=["Health"])
    def health_check(db: Any = Depends(get_database)):
        """Host health check. ``degraded`` is a 503 so a deploy gate fails on it.

        ``database_connected`` is true only after a real query, and the
        ``public_form`` block names any setting the public route cannot serve
        without — a route that answers 503 while /health says healthy is a deploy
        that passes a dead door.
        """
        connected = check_database_connection(db)
        public_problems = public_form.config_problems(settings)
        healthy = connected and not public_problems
        payload: Dict[str, Any] = {
            "status": "healthy" if healthy else "degraded",
            "database_connected": connected,
            "public_form": {
                "salt_configured": "PUBLIC_RATE_LIMIT_SALT" not in public_problems,
                "trust_proxy_configured": "TRUST_PROXY_HEADERS" not in public_problems,
            },
            "version": settings.VERSION,
        }
        if not healthy:
            # A 503 so the deploy gate fails, and the missing names in the message
            # so the operator can act: raising a bare AppError threw the
            # `public_form` block away, which is the one thing they need.
            raise AppError(
                503,
                "degraded",
                "The service is not fully configured: " + ", ".join(public_problems) if public_problems else "The service is not fully configured.",
            )
        return payload

    @application.get("/", tags=["Root"])
    def root() -> Dict[str, Any]:
        return {
            "system": settings.APP_NAME,
            "version": settings.VERSION,
            "documentation": "/docs",
        }

    return application


app = create_app()


if __name__ == "__main__":  # pragma: no cover - the host runs uvicorn directly
    import uvicorn

    uvicorn.run("app.main:app", host="0.0.0.0", port=settings.PORT)
