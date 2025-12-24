from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from routers import ocr

BASE_DIR = Path(__file__).resolve().parent
RESULTS_DIR = BASE_DIR / "results"
MODELS_DIR = BASE_DIR / "models"


def create_directories() -> None:
    """Ensure that required directories exist at application startup."""
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    MODELS_DIR.mkdir(parents=True, exist_ok=True)


def create_app() -> FastAPI:
    """Application factory for FastAPI app."""
    create_directories()

    app = FastAPI(
        title="Passport OCR API",
        description=(
            "API для распознавания и извлечения паспортных данных гражданина РФ "
            "с использованием EasyOCR, кастомного CRNN и PaddleOCR."
        ),
        version="1.0.0",
        contact={
            "name": "ML-Course Passport OCR",
        },
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(ocr.router, prefix="/api/v1/ocr", tags=["OCR"])

    @app.get("/", tags=["Health"])
    async def root() -> dict:
        return {"status": "ok", "message": "Passport OCR API is running"}

    @app.get("/health", tags=["Health"])
    async def health() -> dict:
        return {"status": "healthy"}

    return app


app = create_app()

