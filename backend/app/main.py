import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.database import is_supabase_connected

# Import all modular routes
from app.routes.auth import router as auth_router
from app.routes.workspaces import router as workspaces_router
from app.routes.upload import router as upload_router
from app.routes.feedback import router as feedback_router
from app.routes.analysis import router as analysis_router
from app.routes.trends import router as trends_router
from app.routes.issues import router as issues_router
from app.routes.recommendations import router as recommendations_router
from app.routes.chatbot import router as chatbot_router
from app.routes.integrations import router as integrations_router
from app.routes.reports import router as reports_router

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("ai_feedback_intelligence")

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.VERSION,
    description="Enterprise Multi-Purpose AI Feedback Intelligence System for Lunetron Web Services",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if settings.ENVIRONMENT == "development" else settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routes with /api prefix
api_v1_prefix = "/api"
app.include_router(auth_router, prefix=api_v1_prefix)
app.include_router(workspaces_router, prefix=api_v1_prefix)
app.include_router(upload_router, prefix=api_v1_prefix)
app.include_router(feedback_router, prefix=api_v1_prefix)
app.include_router(analysis_router, prefix=api_v1_prefix)
app.include_router(trends_router, prefix=api_v1_prefix)
app.include_router(issues_router, prefix=api_v1_prefix)
app.include_router(recommendations_router, prefix=api_v1_prefix)
app.include_router(chatbot_router, prefix=api_v1_prefix)
app.include_router(integrations_router, prefix=api_v1_prefix)
app.include_router(reports_router, prefix=api_v1_prefix)


@app.get("/health", tags=["Health"])
@app.get("/api/health", tags=["Health"])
async def health_check():
    """System health check and database connectivity verification"""
    return {
        "status": "healthy",
        "app_name": settings.APP_NAME,
        "version": settings.VERSION,
        "environment": settings.ENVIRONMENT,
        "database_connected": is_supabase_connected()
    }


@app.get("/", tags=["Root"])
async def root():
    return {
        "system": settings.APP_NAME,
        "organization": "Lunetron Web Services",
        "version": settings.VERSION,
        "documentation": "/docs"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=settings.PORT, reload=True)
