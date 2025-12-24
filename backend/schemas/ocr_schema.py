from datetime import date
from typing import Optional

from pydantic import BaseModel, Field


class PassportFields(BaseModel):
    """Structured fields extracted from the passport."""

    full_name: Optional[str] = Field(
        None, description="ФИО гражданина полностью (Иванов Иван Иванович)"
    )
    birth_date: Optional[date] = Field(None, description="Дата рождения")
    passport_series: Optional[str] = Field(None, description="Серия паспорта (4 цифры)")
    passport_number: Optional[str] = Field(None, description="Номер паспорта (6 цифр)")
    division_code: Optional[str] = Field(None, description="Код подразделения (XXX-XXX)")
    issue_date: Optional[date] = Field(None, description="Дата выдачи паспорта")
    issued_by: Optional[str] = Field(None, description="Кем выдан паспорт")
    registration_address: Optional[str] = Field(
        None, description="Адрес регистрации (прописка)"
    )
    gender: Optional[str] = Field(None, description="Пол (M/F)")


class OCRDebugInfo(BaseModel):
    """Optional debug information: raw text blocks from different OCR engines."""

    easyocr_text: Optional[str] = Field(
        None, description="Сырые результаты EasyOCR, склеенные в один текст"
    )
    paddleocr_text: Optional[str] = Field(
        None, description="Сырые результаты PaddleOCR, склеенные в один текст"
    )
    combined_text: Optional[str] = Field(
        None, description="Объединённый текст после простого слияния результатов"
    )


class OCRMetadata(BaseModel):
    """Metadata about OCR processing."""

    engine: str = Field(..., description="Использованный OCR движок")
    confidence: float = Field(..., description="Средняя уверенность распознавания")
    processing_ms: int = Field(..., description="Время обработки в миллисекундах")


class OCRResult(BaseModel):
    """Final recognition result with structured passport fields."""

    fields: PassportFields
    debug: Optional[OCRDebugInfo] = None
    metadata: Optional[OCRMetadata] = None
    raw_text: Optional[str] = Field(None, description="Сырой распознанный текст")


class OCRResultResponse(BaseModel):
    """Response model that additionally contains unique result identifier."""

    id: str = Field(..., description="Уникальный идентификатор результата")
    full_name: Optional[str] = None
    series: Optional[str] = None
    number: Optional[str] = None
    birth_date: Optional[str] = None
    birth_place: Optional[str] = None
    gender: Optional[str] = None
    division_code: Optional[str] = None
    issue_date: Optional[str] = None
    issued_by: Optional[str] = None
    registration_address: Optional[str] = None
    raw_text: Optional[str] = None
    confidence: Optional[float] = None
    model: Optional[str] = None
    processed_at: Optional[str] = None

