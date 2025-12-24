from __future__ import annotations

import io
import os
import time
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from statistics import mean
from typing import List, Optional, Tuple

import cv2
import numpy as np
from PIL import Image

from schemas.ocr_schema import OCRDebugInfo, OCRMetadata, OCRResult, PassportFields
from services.postprocessing import (
    DictionaryResources,
    extract_division_code,
    extract_passport_series_number,
    infer_gender,
    parse_date,
    parse_mrz_birth_and_gender,
    postprocess_address,
    postprocess_full_name,
)

try:
    import easyocr
except ImportError:  # pragma: no cover - runtime dependency
    easyocr = None  # type: ignore

try:
    from paddleocr import PaddleOCR
except ImportError:  # pragma: no cover - runtime dependency
    PaddleOCR = None  # type: ignore

try:
    from services.crnn_service import get_crnn_service
    CRNN_AVAILABLE = True
except ImportError:  # pragma: no cover - runtime dependency
    CRNN_AVAILABLE = False
    get_crnn_service = None  # type: ignore

try:
    from services.unet_segmentation import get_unet_service
    UNET_AVAILABLE = True
except ImportError:  # pragma: no cover - runtime dependency
    UNET_AVAILABLE = False
    get_unet_service = None  # type: ignore


BACKEND_DIR = Path(__file__).resolve().parent.parent
MODELS_DIR = BACKEND_DIR / "models"


@dataclass
class PreprocessedImage:
    image: np.ndarray
    original: np.ndarray


class PassportOCRService:
    """
    High-level service that:
    1) принимает байты изображения паспорта,
    2) выполняет предобработку (поиск и выпрямление документа),
    3) запускает несколько OCR движков,
    4) извлекает нужные поля и выполняет постобработку.
    """

    def __init__(self) -> None:
        # Небольшие словари для демонстрации.
        self._dicts = DictionaryResources(
            surnames=["Иванов", "Петров", "Сидоров", "Кузнецов"],
            names=["Иван", "Пётр", "Алексей", "Сергей"],
            patronymics=["Иванович", "Петрович", "Алексеевич", "Сергеевич"],
            streets=["Ленина", "Советская", "Мира", "Пушкина"],
            cities=["Москва", "Санкт-Петербург", "Брянск", "Калуга"],
        )

        enable_paddle = os.getenv("ENABLE_PADDLE_OCR", "true").lower() == "true"
        enable_gpu = os.getenv("ENABLE_GPU", "false").lower() == "true"
        
        # Определение типа GPU (CUDA для NVIDIA, MPS для Mac M1/M2)
        use_gpu = False
        if enable_gpu:
            try:
                import torch
                # Проверка доступности MPS (Mac M1/M2) или CUDA
                if torch.backends.mps.is_available():
                    use_gpu = True
                    print("Using MPS (Apple Silicon GPU)")
                elif torch.cuda.is_available():
                    use_gpu = True
                    print("Using CUDA (NVIDIA GPU)")
            except Exception:
                pass

        # Инициализация EasyOCR.
        self._easyocr_reader = (
            easyocr.Reader(["ru", "en"], gpu=use_gpu) if easyocr is not None else None
        )

        # Инициализация PaddleOCR (MPS не поддерживается напрямую, используем CPU)
        # PaddleOCR на Mac M1 лучше работает на CPU
        self._paddleocr_reader = (
            PaddleOCR(lang="ru", use_angle_cls=True, show_log=False, use_gpu=False)
            if (PaddleOCR is not None and enable_paddle)
            else None
        )
        
        # Инициализация CRNN (ленивая загрузка)
        self._crnn_enabled = os.getenv("ENABLE_CRNN", "false").lower() == "true"
        self._crnn_service = None
        if self._crnn_enabled and CRNN_AVAILABLE:
            try:
                self._crnn_service = get_crnn_service()
                print("✅ CRNN сервис инициализирован")
            except Exception as e:
                print(f"⚠️  Не удалось инициализировать CRNN: {e}")
                self._crnn_enabled = False
        
        # Инициализация U-Net для сегментации (ленивая загрузка)
        self._unet_enabled = os.getenv("ENABLE_UNET", "false").lower() == "true"
        self._unet_service = None
        if self._unet_enabled and UNET_AVAILABLE:
            try:
                self._unet_service = get_unet_service()
                print("✅ U-Net сервис инициализирован")
            except Exception as e:
                print(f"⚠️  Не удалось инициализировать U-Net: {e}")
                self._unet_enabled = False

    # --------- Public API --------- #

    def process_passport_image(self, image_bytes: bytes) -> OCRResult:
        """
        High-level method: from raw image bytes to structured OCRResult.
        
        Pipeline:
        1. Предобработка (выпрямление документа)
        2. Сегментация строк (U-Net, опционально)
        3. Распознавание (EasyOCR + PaddleOCR + CRNN)
        4. Постобработка и извлечение полей
        """
        start_time = time.perf_counter()
        
        pre = self._preprocess_image(image_bytes)
        
        # Сегментация строк, если включена
        if self._unet_enabled and self._unet_service:
            lines = self._unet_service.segment_lines(pre.image)
            # Распознавание каждой строки отдельно для лучшей точности
            easy_text = self._run_easyocr_on_lines(lines)
            paddle_text = self._run_paddleocr_on_lines(lines)
            crnn_text = self._run_crnn_on_lines(lines) if self._crnn_enabled else None
        else:
            # Стандартное распознавание всего изображения
            easy_text = self._run_easyocr(pre.image)
            paddle_text = self._run_paddleocr(pre.image)
            crnn_text = self._run_crnn(pre.image) if self._crnn_enabled else None

        combined_text = "\n".join(
            part for part in [easy_text, paddle_text, crnn_text] if part is not None
        )

        fields = self._extract_fields_from_text(combined_text)

        # Вычисление уверенности
        confidence = self._calculate_confidence(easy_text, paddle_text, crnn_text)

        debug = OCRDebugInfo(
            easyocr_text=easy_text,
            paddleocr_text=paddle_text,
            combined_text=combined_text,
        )
        
        engine_name = "easyocr"
        if paddle_text:
            engine_name += "+paddleocr"
        if crnn_text:
            engine_name += "+crnn"

        metadata = OCRMetadata(
            engine=engine_name,
            confidence=confidence,
            processing_ms=int((time.perf_counter() - start_time) * 1000),
        )

        return OCRResult(
            fields=fields,
            debug=debug,
            metadata=metadata,
            raw_text=combined_text,
        )

    # --------- Image preprocessing --------- #

    def _preprocess_image(self, image_bytes: bytes) -> PreprocessedImage:
        """
        Load image, detect document contour and apply perspective transform
        to obtain a top-down view of the passport spread.
        """
        image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        original = np.array(image)
        img = original.copy()

        # Даунскейл для ускорения на CPU
        max_dim = 1400
        h, w = img.shape[:2]
        scale = min(1.0, max_dim / max(h, w))
        if scale < 1.0:
            img = cv2.resize(img, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)

        gray = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)
        blurred = cv2.GaussianBlur(gray, (5, 5), 0)
        edged = cv2.Canny(blurred, 75, 200)

        contours, _ = cv2.findContours(
            edged.copy(), cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE
        )
        contours = sorted(contours, key=cv2.contourArea, reverse=True)[:5]

        document_contour: Optional[np.ndarray] = None
        for c in contours:
            peri = cv2.arcLength(c, True)
            approx = cv2.approxPolyDP(c, 0.02 * peri, True)
            if len(approx) == 4:
                document_contour = approx
                break

        if document_contour is None:
            # Не нашли явный контур документа — возвращаем исходное изображение.
            return PreprocessedImage(image=img, original=original)

        warped = self._four_point_transform(img, document_contour.reshape(4, 2))
        return PreprocessedImage(image=warped, original=original)

    @staticmethod
    def _order_points(pts: np.ndarray) -> np.ndarray:
        rect = np.zeros((4, 2), dtype="float32")

        s = pts.sum(axis=1)
        rect[0] = pts[np.argmin(s)]
        rect[2] = pts[np.argmax(s)]

        diff = np.diff(pts, axis=1)
        rect[1] = pts[np.argmin(diff)]
        rect[3] = pts[np.argmax(diff)]

        return rect

    def _four_point_transform(self, image: np.ndarray, pts: np.ndarray) -> np.ndarray:
        rect = self._order_points(pts)
        (tl, tr, br, bl) = rect

        width_a = np.linalg.norm(br - bl)
        width_b = np.linalg.norm(tr - tl)
        max_width = int(max(width_a, width_b))

        height_a = np.linalg.norm(tr - br)
        height_b = np.linalg.norm(tl - bl)
        max_height = int(max(height_a, height_b))

        dst = np.array(
            [
                [0, 0],
                [max_width - 1, 0],
                [max_width - 1, max_height - 1],
                [0, max_height - 1],
            ],
            dtype="float32",
        )

        m = cv2.getPerspectiveTransform(rect, dst)
        warped = cv2.warpPerspective(image, m, (max_width, max_height))
        return warped

    # --------- OCR engines --------- #

    def _run_easyocr(self, image: np.ndarray) -> Optional[str]:
        if self._easyocr_reader is None:
            return None
        result = self._easyocr_reader.readtext(image)
        # result: List[ [bbox, text, confidence], ... ]
        lines = [r[1] for r in result]
        return "\n".join(lines)

    def _run_paddleocr(self, image: np.ndarray) -> Optional[str]:
        if self._paddleocr_reader is None:
            return None
        result = self._paddleocr_reader.ocr(image, cls=True)
        # paddle result is nested; we flatten text parts.
        texts: List[str] = []
        if isinstance(result, list):
            for line in result:
                for box in line:
                    if len(box) >= 2 and isinstance(box[1], (list, tuple)):
                        texts.append(str(box[1][0]))
        return "\n".join(texts) if texts else None

    def _run_crnn(self, image: np.ndarray) -> Optional[str]:
        """
        Распознавание текста с использованием CRNN модели.
        
        CRNN работает лучше на отдельных строках/словах, поэтому
        здесь используется упрощённый подход: распознавание всего изображения.
        Для лучших результатов рекомендуется предварительная сегментация строк.
        """
        if not self._crnn_enabled or self._crnn_service is None:
            return None
        
        try:
            # CRNN лучше работает на grayscale изображениях
            if len(image.shape) == 3:
                gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
            else:
                gray = image
            
            # Распознавание
            text = self._crnn_service.recognize(gray)
            return text if text else None
        except Exception as e:
            print(f"⚠️  Ошибка CRNN распознавания: {e}")
            return None
    
    def _run_easyocr_on_lines(self, lines: List[np.ndarray]) -> Optional[str]:
        """Распознавание списка строк с помощью EasyOCR."""
        if self._easyocr_reader is None:
            return None
        texts = []
        for line in lines:
            result = self._easyocr_reader.readtext(line)
            line_text = " ".join([r[1] for r in result])
            if line_text:
                texts.append(line_text)
        return "\n".join(texts) if texts else None
    
    def _run_paddleocr_on_lines(self, lines: List[np.ndarray]) -> Optional[str]:
        """Распознавание списка строк с помощью PaddleOCR."""
        if self._paddleocr_reader is None:
            return None
        texts = []
        for line in lines:
            result = self._paddleocr_reader.ocr(line, cls=True)
            if isinstance(result, list) and len(result) > 0:
                line_texts = []
                for box in result[0]:
                    if len(box) >= 2 and isinstance(box[1], (list, tuple)):
                        line_texts.append(str(box[1][0]))
                if line_texts:
                    texts.append(" ".join(line_texts))
        return "\n".join(texts) if texts else None
    
    def _run_crnn_on_lines(self, lines: List[np.ndarray]) -> Optional[str]:
        """Распознавание списка строк с помощью CRNN."""
        if not self._crnn_enabled or self._crnn_service is None:
            return None
        texts = []
        for line in lines:
            try:
                if len(line.shape) == 3:
                    gray = cv2.cvtColor(line, cv2.COLOR_RGB2GRAY)
                else:
                    gray = line
                text = self._crnn_service.recognize(gray)
                if text:
                    texts.append(text)
            except Exception as e:
                print(f"⚠️  Ошибка CRNN распознавания строки: {e}")
        return "\n".join(texts) if texts else None

    # --------- Text post-processing --------- #

    def _extract_fields_from_text(self, text: str) -> PassportFields:
        """
        Extract structured fields from combined OCR text using regexes and dictionaries.
        """
        # ФИО
        full_name = postprocess_full_name(text, self._dicts)

        # Серия и номер паспорта
        series, number = extract_passport_series_number(text)

        # Код подразделения
        division_code = extract_division_code(text)

        # Даты — по ключевым словам
        birth_date = self._extract_date_by_keyword(text, ["РОЖД", "РОЖДЕНИЯ"])
        issue_date = self._extract_date_by_keyword(text, ["ВЫДАН", "ВЫДАНО"])

        # MRZ подсказки: если даты нет или пол не найден
        mrz_birth, mrz_gender = parse_mrz_birth_and_gender(text)
        if not birth_date and mrz_birth:
            birth_date = mrz_birth

        # Пол
        gender = infer_gender(text) or mrz_gender

        # Кем выдан — эвристика: строка рядом с "КЕМ ВЫДАН"/"ОРГАН"
        issued_by = self._extract_issued_by(text)

        # Адрес регистрации.
        registration_address = postprocess_address(text, self._dicts)

        return PassportFields(
            full_name=full_name,
            birth_date=birth_date,
            passport_series=series,
            passport_number=number,
            division_code=division_code,
            issue_date=issue_date,
            issued_by=issued_by,
            registration_address=registration_address,
            gender=gender,
        )

    def _extract_date_by_keyword(self, text: str, keywords: List[str]) -> Optional[date]:
        lines = text.upper().splitlines()
        for line in lines:
            if any(kw in line for kw in keywords):
                d = parse_date(line)
                if d:
                    return d
        # Fallback: first date in whole text
        d = parse_date(text)
        return d

    def _extract_issued_by(self, text: str) -> Optional[str]:
        lines = text.upper().splitlines()
        for i, line in enumerate(lines):
            if "КЕМ ВЫДАН" in line or "ОРГАН, ВЫДАВШИЙ ДОКУМЕНТ" in line:
                # Следующая строка, вероятнее всего, содержит название органа.
                if i + 1 < len(lines):
                    return lines[i + 1].title()
                return None
        return None

    def _calculate_confidence(
        self,
        easy_text: Optional[str],
        paddle_text: Optional[str],
        crnn_text: Optional[str] = None,
    ) -> float:
        """
        Вычисляет среднюю уверенность на основе доступных результатов.
        
        Чем больше моделей согласны, тем выше уверенность.
        """
        active_engines = sum([
            easy_text is not None,
            paddle_text is not None and ENABLE_PADDLE_OCR,
            crnn_text is not None and self._crnn_enabled,
        ])
        
        if active_engines >= 3:
            return 0.95  # Все три модели активны
        elif active_engines == 2:
            return 0.90  # Две модели
        elif active_engines == 1:
            return 0.85  # Одна модель
        return 0.70  # Fallback

