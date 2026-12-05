
from pathlib import Path

from fastapi import FastAPI, Depends, HTTPException
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.database import get_db
from app.routers import (
    auth,
    users,
    leads,
    deposits,
    commission_rules,
    commissions,
    reports,
)


app = FastAPI(
    title=settings.APP_NAME,
    description="LeadFlow CRM - Lead Management and Automated Commission System",
    version="1.0.0"
)


# Register API routers
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(leads.router)
app.include_router(deposits.router)
app.include_router(commission_rules.router)
app.include_router(commissions.router)
app.include_router(reports.router)


@app.get("/")
def home():
    return {
        "message": "Welcome to LeadFlow CRM",
        "status": "running"
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "application": settings.APP_NAME
    }


@app.get("/health/db")
def database_health(db: Session = Depends(get_db)):
    try:
        result = db.execute(
            text("SELECT current_database()")
        ).scalar_one()

        return {
            "status": "connected",
            "database": result
        }

    except SQLAlchemyError:
        raise HTTPException(
            status_code=503,
            detail="Database connection failed. Check your PostgreSQL configuration."
        )


# Serve the HTML/CSS/JavaScript frontend
FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"

app.mount(
    "/ui",
    StaticFiles(directory=str(FRONTEND_DIR), html=True),
    name="frontend"
)
