"""
Main FastAPI application entry point for the AI-Powered Prep & Deploy Portal.
Serves both the REST API (/api/*) and the frontend static files (/).
"""

import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.database import init_db
from backend.routes import accounts, analysis, assessments, associates, interviews, reports

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize SQLite tables and seed demo data when the server starts."""
    init_db()
    yield


app = FastAPI(
    title="AI-Powered Prep & Deploy Portal API",
    description="REST API for preparing IT associates for client accounts.",
    version="1.0.0",
    lifespan=lifespan,
)

# Allow local development calls cleanly
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API routers
app.include_router(accounts.router)
app.include_router(associates.router)
app.include_router(analysis.router)
app.include_router(assessments.router)
app.include_router(interviews.router)
app.include_router(reports.router)


@app.get("/api/health")
def health_check():
    """Simple health check endpoint."""
    return {"status": "ok", "service": "Prep & Deploy Portal"}


# Mount frontend static assets (CSS & JS)
if os.path.isdir(FRONTEND_DIR):
    app.mount("/css", StaticFiles(directory=os.path.join(FRONTEND_DIR, "css")), name="css")
    app.mount("/js", StaticFiles(directory=os.path.join(FRONTEND_DIR, "js")), name="js")


@app.get("/")
def serve_frontend():
    """Serve the single-page portal application."""
    index_path = os.path.join(FRONTEND_DIR, "index.html")
    return FileResponse(index_path)
