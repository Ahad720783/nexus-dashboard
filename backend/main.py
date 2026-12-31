from contextlib import asynccontextmanager
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from .database import Base, SessionLocal, engine, verify_db_connection
from .routers import analysis_router, auth_router, dashboard_router, papers_router
from .seed import seed_reference_algorithms
from .validator import MAX_FILE_SIZE, validate_algorithm_document


@asynccontextmanager
async def lifespan(app: FastAPI):
    verify_db_connection(engine)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_reference_algorithms(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="MetaEquiv Analysis Engine API",
    description="Backend API for MetaEquiv mathematical extraction, symbolic normalization, structural comparison, and novelty evaluation",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router.router)
app.include_router(papers_router.router)
app.include_router(analysis_router.router)
app.include_router(dashboard_router.router)


@app.get("/api/health")
async def health_check():
    return {
        "status": "healthy",
        "service": "MetaEquiv Analysis Engine",
        "version": "2.0.0",
    }


@app.post("/api/algorithms/validate-file")
async def validate_file(file: UploadFile = File(...)):
    """
    Validates an uploaded algorithm document (PDF, DOCX, TXT)
    to check whether it contains a nature-inspired metaheuristic algorithm.
    """
    if not file or not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")

    filename = file.filename.replace("\\", "/").split("/")[-1]
    try:
        contents = await file.read()
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to read uploaded file: {str(e)}")

    if len(contents) > MAX_FILE_SIZE:
        size_mb = round(len(contents) / (1024 * 1024), 2)
        return {
            "accepted": False,
            "filename": filename,
            "detected_algorithms": [],
            "reason": f"File size exceeds the 10 MB limit ({size_mb} MB). Please upload a smaller document.",
            "evidence": [],
            "extracted_text_length": 0,
        }

    return validate_algorithm_document(filename, contents)
