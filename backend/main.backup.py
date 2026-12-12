from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

app = FastAPI(
    title="JobGuard AI API",
    description="Job Posting Authenticity Detection API",
    version="1.0.0"
)

# Allow requests from our React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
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
        "message": "Welcome to JobGuard AI API",
        "status": "running"
    }


@app.get("/api/health")
def health_check():
    return {
        "status": "healthy",
        "service": "JobGuard AI",
        "model_status": "training_or_not_connected"
    }


@app.post("/api/analyze")
def analyze_job(job: JobRequest):

    # Actual trained model will be connected here.
    # Do not generate placeholder predictions.

    raise HTTPException(
        status_code=503,
        detail={
            "code": "MODEL_NOT_READY",
            "message": (
                "The AI model is not connected yet. "
                "Please try again after model integration."
            )
        }
    )