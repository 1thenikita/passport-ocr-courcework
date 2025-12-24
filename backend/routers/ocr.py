import json
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, File, HTTPException, UploadFile

from schemas.ocr_schema import OCRResult, OCRResultResponse
from services.ocr_service import PassportOCRService

router = APIRouter()

_service = PassportOCRService()

BACKEND_DIR = Path(__file__).resolve().parent.parent
RESULTS_DIR = BACKEND_DIR / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)


@router.post("/process", response_model=OCRResultResponse, summary="Распознать паспорт РФ")
async def process_passport(file: UploadFile = File(...)) -> OCRResultResponse:
    """
    Основной endpoint для распознавания паспорта.

    Принимает изображение (фото/скан основного разворота российского паспорта),
    выполняет предобработку (определение документа, перспективное преобразование),
    OCR с несколькими моделями и постобработку.
    """
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Файл должен быть изображением")

    image_bytes = await file.read()
    result: OCRResult = _service.process_passport_image(image_bytes=image_bytes)

    result_id = str(uuid4())
    processed_at = datetime.now().isoformat()

    # Преобразуем результат в формат ответа
    response_data = OCRResultResponse(
        id=result_id,
        full_name=result.fields.full_name,
        series=result.fields.passport_series,
        number=result.fields.passport_number,
        birth_date=result.fields.birth_date.isoformat() if result.fields.birth_date else None,
        birth_place=None,  # Можно добавить извлечение места рождения
        gender=result.fields.gender,
        division_code=result.fields.division_code,
        issue_date=result.fields.issue_date.isoformat() if result.fields.issue_date else None,
        issued_by=result.fields.issued_by,
        registration_address=result.fields.registration_address,
        raw_text=result.raw_text,
        confidence=result.metadata.confidence if result.metadata else None,
        model=result.metadata.engine if result.metadata else None,
        processed_at=processed_at,
    )

    # Сохраняем результат
    result_path = RESULTS_DIR / f"{result_id}.json"
    result_path.write_text(response_data.json(), encoding="utf-8")

    return response_data


@router.get("/result/{result_id}", response_model=OCRResultResponse, summary="Получить результат по ID")
async def get_result(result_id: str) -> OCRResultResponse:
    """Получить сохранённый результат распознавания по уникальному идентификатору."""
    result_path = RESULTS_DIR / f"{result_id}.json"
    if not result_path.exists():
        raise HTTPException(status_code=404, detail="Результат с таким ID не найден")

    data = json.loads(result_path.read_text(encoding="utf-8"))
    return OCRResultResponse(**data)

