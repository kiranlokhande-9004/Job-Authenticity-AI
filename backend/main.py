import os
from backend.model_service import classify_job
from backend.dataset_insights import router as dataset_insights_router
import sqlite3
import json

from pathlib import Path
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field


# DATABASE
DB_PATH = Path(__file__).resolve().parent / "jobguard.db"


def get_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database():

    with get_connection() as connection:

        # Completed AI predictions
        connection.execute("""
            CREATE TABLE IF NOT EXISTS analyses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_title TEXT,
                company_name TEXT,
                prediction TEXT NOT NULL,
                score_percent REAL,
                explanation TEXT,
                indicators TEXT,
                created_at TEXT NOT NULL
            )
        """)

        # Submitted jobs
        connection.execute("""
            CREATE TABLE IF NOT EXISTS submissions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_title TEXT DEFAULT '',
                company_name TEXT DEFAULT '',
                created_at TEXT NOT NULL
            )
        """)

        # Check existing database columns
        columns = {
            row["name"]
            for row in connection.execute(
                "PRAGMA table_info(submissions)"
            ).fetchall()
        }

        # Add status column if it does not exist
        if "status" not in columns:
            connection.execute("""
                ALTER TABLE submissions
                ADD COLUMN status TEXT NOT NULL
                DEFAULT 'Pending Analysis'
            """)
        # Store submitted jobs awaiting AI analysis
        connection.execute("""
            CREATE TABLE IF NOT EXISTS submissions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_title TEXT DEFAULT '',
                company_name TEXT DEFAULT '',
                created_at TEXT NOT NULL
            )
        """)


# SAVE COMPLETED PREDICTION
def save_analysis(
    job_title,
    company_name,
    prediction,
    score_percent=None,
    explanation="",
    indicators=None
):
    with get_connection() as connection:
        cursor = connection.execute("""
            INSERT INTO analyses (
                job_title,
                company_name,
                prediction,
                score_percent,
                explanation,
                indicators,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            job_title,
            company_name,
            prediction,
            score_percent,
            explanation,
            json.dumps(indicators or []),
            datetime.now(timezone.utc).isoformat()
        ))

        return cursor.lastrowid


# APPLICATION
app = FastAPI(
    title="JobGuard AI API",
    description="Job Posting Authenticity Detection API",
    version="1.0.0"
)
app.include_router(dataset_insights_router)


@app.on_event("startup")
def startup():
    initialize_database()


frontend_origins = [
    origin.strip()
    for origin in os.getenv(
        "FRONTEND_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173"
    ).split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=frontend_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class JobRequest(BaseModel):
    job_title: str = ""
    company_name: str = ""
    job_description: str = Field(min_length=30)


@app.get("/")
def home():
    return {
        "message": "Welcome to JobGuard AI",
        "status": "running"
    }


@app.get("/api/health")
def health_check():
    return {
        "status": "healthy",
        "service": "JobGuard AI",
        "model_status": "training_or_not_connected"
    }


# ANALYSIS API
@app.post("/api/analyze")
async def analyze_job(job: JobRequest):

    # Save submission first.
    with get_connection() as connection:

        cursor = connection.execute("""
            INSERT INTO submissions (
                job_title,
                company_name,
                created_at,
                status
            )
            VALUES (?, ?, ?, ?)
        """, (
            job.job_title,
            job.company_name,
            datetime.now(timezone.utc).isoformat(),
            "Pending Analysis"
        ))

        submission_id = cursor.lastrowid

    try:

        # Call hosted AI model.
        result = await classify_job(
            job.job_title,
            job.company_name,
            job.job_description
        )

        # Save actual prediction.
        save_analysis(
            job_title=job.job_title,
            company_name=job.company_name,
            prediction=result["prediction"],
            score_percent=None,
            explanation=result["explanation"],
            indicators=result["indicators"]
        )

        # Update submission status.
        with get_connection() as connection:

            connection.execute("""
                UPDATE submissions
                SET status = ?
                WHERE id = ?
            """, (
                "Completed",
                submission_id
            ))

        return {
            **result,
            "submission_id": submission_id
        }

    except HTTPException:

        with get_connection() as connection:

            connection.execute("""
                UPDATE submissions
                SET status = ?
                WHERE id = ?
            """, (
                "Inference Failed",
                submission_id
            ))

        raise

    # Actual AI prediction is still unavailable.
    raise HTTPException(
        status_code=503,
        detail={
            "code": "MODEL_NOT_READY",
            "message": (
                "Your job submission was received successfully. "
                "AI classification is pending model integration."
            )
        }
    )
# FETCH SUBMITTED JOBS
@app.get("/api/submissions")
def get_submissions():

    with get_connection() as connection:
        rows = connection.execute("""
            SELECT
                id,
                job_title,
                company_name,
                status,
                created_at
            FROM submissions
            ORDER BY id DESC
            LIMIT 100
        """).fetchall()

    return [
        {
            "id": row["id"],
            "job_title": row["job_title"],
            "company_name": row["company_name"],
            "status": row["status"],
            "created_at": row["created_at"]
        }
        for row in rows
    ]
# FETCH HISTORY
@app.get("/api/history")
def get_history():

    with get_connection() as connection:
        rows = connection.execute("""
            SELECT *
            FROM analyses
            ORDER BY id DESC
            LIMIT 100
        """).fetchall()

    results = []

    for row in rows:
        results.append({
            "id": row["id"],
            "job_title": row["job_title"],
            "company_name": row["company_name"],
            "prediction": row["prediction"],
            "score_percent": row["score_percent"],
            "explanation": row["explanation"],
            "indicators": json.loads(row["indicators"] or "[]"),
            "created_at": row["created_at"]
        })

    return results

# DASHBOARD STATISTICS
@app.get("/api/stats")
def get_stats():

    with get_connection() as connection:

        row = connection.execute("""
            SELECT
                (SELECT COUNT(*) FROM submissions)
                    AS submitted_jobs,

                (SELECT COUNT(*) FROM analyses)
                    AS total_analyses,

                (SELECT COUNT(*) FROM analyses
                    WHERE prediction = 'REAL')
                    AS real_count,

                (SELECT COUNT(*) FROM analyses
                    WHERE prediction = 'FAKE')
                    AS fake_count

        """).fetchone()

    return {
        "submitted_jobs": row["submitted_jobs"],
        "total_analyses": row["total_analyses"],
        "real_count": row["real_count"],
        "fake_count": row["fake_count"]
    }
# DELETE ONE HISTORY RECORD
@app.delete("/api/history/{analysis_id}")
def delete_history(analysis_id: int):

    with get_connection() as connection:
        cursor = connection.execute(
            "DELETE FROM analyses WHERE id = ?",
            (analysis_id,)
        )

        if cursor.rowcount == 0:
            raise HTTPException(
                status_code=404,
                detail="Analysis record not found"
            )

    return {"message": "Analysis deleted successfully"}


# CLEAR HISTORY
@app.delete("/api/history")
def clear_history():

    with get_connection() as connection:
        connection.execute("DELETE FROM analyses")

    return {"message": "Analysis history cleared"}