"""
CRNN сервис для распознавания текста на русском языке.

Основан на архитектуре из U-Net_OCR репозитория:
https://github.com/vanya-robot/U-Net_OCR

Архитектура CRNN:
- CNN layers для извлечения признаков
- RNN layers (LSTM/BiLSTM) для обработки последовательностей
- CTC Loss для обучения без выравнивания
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import List, Optional

import numpy as np
import torch
import torch.nn as nn
from PIL import Image

BACKEND_DIR = Path(__file__).resolve().parent.parent
MODELS_DIR = BACKEND_DIR / "models"
CRNN_MODEL_PATH = MODELS_DIR / "crnn" / "crnn_russian_passport.pth"


class CRNN(nn.Module):
    """
    CRNN архитектура для распознавания текста.
    
    Структура:
    - CNN: извлечение признаков из изображения
    - RNN: обработка последовательности признаков
    - CTC: декодирование последовательности в текст
    """
    
    def __init__(
        self,
        img_height: int = 32,
        num_channels: int = 1,
        num_classes: int = 37,  # 33 русские буквы + 10 цифр + спецсимволы
        hidden_size: int = 256,
        num_lstm_layers: int = 2,
    ):
        super().__init__()
        
        # CNN для извлечения признаков
        self.cnn = nn.Sequential(
            # Block 1
            nn.Conv2d(num_channels, 64, kernel_size=3, padding=1),
            nn.BatchNorm2d(64),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(2, 2),  # 16x
            
            # Block 2
            nn.Conv2d(64, 128, kernel_size=3, padding=1),
            nn.BatchNorm2d(128),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(2, 2),  # 8x
            
            # Block 3
            nn.Conv2d(128, 256, kernel_size=3, padding=1),
            nn.BatchNorm2d(256),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(2, 2),  # 4x
            
            # Block 4
            nn.Conv2d(256, 256, kernel_size=3, padding=1),
            nn.BatchNorm2d(256),
            nn.ReLU(inplace=True),
            nn.MaxPool2d((2, 1)),  # 2x по высоте
            
            # Block 5
            nn.Conv2d(256, 512, kernel_size=3, padding=1),
            nn.BatchNorm2d(512),
            nn.ReLU(inplace=True),
            nn.MaxPool2d((2, 1)),  # 1x по высоте
            
            # Block 6
            nn.Conv2d(512, 512, kernel_size=2, padding=0),
            nn.BatchNorm2d(512),
            nn.ReLU(inplace=True),
        )
        
        # RNN для обработки последовательности
        self.rnn = nn.LSTM(
            input_size=512,
            hidden_size=hidden_size,
            num_layers=num_lstm_layers,
            bidirectional=True,
            batch_first=True,
        )
        
        # Линейный слой для классификации
        self.fc = nn.Linear(hidden_size * 2, num_classes)
        
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # CNN feature extraction
        conv = self.cnn(x)
        
        # Reshape для RNN: (batch, channels, height, width) -> (batch, width, channels*height)
        batch_size, channels, height, width = conv.size()
        conv = conv.permute(0, 3, 1, 2)  # (batch, width, channels, height)
        conv = conv.reshape(batch_size, width, channels * height)
        
        # RNN
        rnn_out, _ = self.rnn(conv)
        
        # Classification
        output = self.fc(rnn_out)
        
        return output


class CRNNService:
    """
    Сервис для распознавания текста с использованием CRNN модели.
    
    Использование:
        service = CRNNService()
        text = service.recognize(image_array)
    """
    
    # Русский алфавит + цифры + спецсимволы
    CHARS = "АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ0123456789-."
    CHAR_TO_IDX = {char: idx for idx, char in enumerate(CHARS)}
    IDX_TO_CHAR = {idx: char for idx, char in enumerate(CHARS)}
    BLANK_IDX = len(CHARS)  # CTC blank token
    
    def __init__(self, model_path: Optional[Path] = None, device: Optional[str] = None):
        """
        Инициализация CRNN сервиса.
        
        Args:
            model_path: Путь к обученной модели. Если None, используется путь по умолчанию.
            device: Устройство для вычислений ('cpu', 'cuda', 'mps'). Если None, определяется автоматически.
        """
        self.model_path = model_path or CRNN_MODEL_PATH
        
        # Определение устройства
        if device is None:
            if torch.cuda.is_available():
                self.device = "cuda"
            elif hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
                self.device = "mps"
            else:
                self.device = "cpu"
        else:
            self.device = device
        
        # Инициализация модели
        self.model = CRNN(
            img_height=32,
            num_channels=1,
            num_classes=len(self.CHARS) + 1,  # +1 для blank token
        )
        
        # Загрузка весов, если модель существует
        if self.model_path.exists():
            try:
                checkpoint = torch.load(self.model_path, map_location=self.device)
                if isinstance(checkpoint, dict) and "model_state_dict" in checkpoint:
                    self.model.load_state_dict(checkpoint["model_state_dict"])
                else:
                    self.model.load_state_dict(checkpoint)
                self.model.eval()
                print(f"✅ CRNN модель загружена из {self.model_path}")
            except Exception as e:
                print(f"⚠️  Не удалось загрузить CRNN модель: {e}")
                print("   Используется модель без предобученных весов")
        else:
            print(f"⚠️  CRNN модель не найдена: {self.model_path}")
            print("   Используется модель без предобученных весов")
        
        self.model.to(self.device)
        self.model.eval()
    
    def preprocess_image(self, image: np.ndarray, target_height: int = 32) -> torch.Tensor:
        """
        Предобработка изображения для CRNN.
        
        Args:
            image: Изображение в формате numpy array (H, W) или (H, W, 3)
            target_height: Целевая высота изображения
            
        Returns:
            Тензор в формате (1, 1, H, W) для модели
        """
        # Конвертация в grayscale, если нужно
        if len(image.shape) == 3:
            if image.shape[2] == 3:
                # RGB to grayscale
                image = np.dot(image[..., :3], [0.2989, 0.5870, 0.1140])
            elif image.shape[2] == 4:
                # RGBA to grayscale
                image = np.dot(image[..., :3], [0.2989, 0.5870, 0.1140])
        
        # Нормализация высоты
        h, w = image.shape
        scale = target_height / h
        new_w = int(w * scale)
        
        # Resize
        from PIL import Image as PILImage
        pil_img = PILImage.fromarray(image.astype(np.uint8))
        pil_img = pil_img.resize((new_w, target_height), PILImage.LANCZOS)
        image = np.array(pil_img)
        
        # Нормализация
        image = image.astype(np.float32) / 255.0
        image = (image - 0.5) / 0.5  # Normalize to [-1, 1]
        
        # Преобразование в тензор
        tensor = torch.from_numpy(image).unsqueeze(0).unsqueeze(0)  # (1, 1, H, W)
        
        return tensor.to(self.device)
    
    def decode_ctc(self, output: torch.Tensor) -> str:
        """
        Декодирование CTC выхода в текст.
        
        Args:
            output: Выход модели (batch, seq_len, num_classes)
            
        Returns:
            Распознанный текст
        """
        # Greedy decoding
        _, preds = output.max(2)  # (batch, seq_len)
        preds = preds.cpu().numpy()[0]
        
        # CTC decoding: удаление повторений и blank tokens
        decoded = []
        prev = None
        for idx in preds:
            if idx != prev and idx != self.BLANK_IDX:
                if idx < len(self.CHARS):
                    decoded.append(self.IDX_TO_CHAR[idx])
            prev = idx
        
        return "".join(decoded)
    
    def recognize(self, image: np.ndarray) -> str:
        """
        Распознавание текста на изображении.
        
        Args:
            image: Изображение в формате numpy array
            
        Returns:
            Распознанный текст
        """
        with torch.no_grad():
            # Предобработка
            tensor = self.preprocess_image(image)
            
            # Распознавание
            output = self.model(tensor)
            
            # Декодирование
            text = self.decode_ctc(output)
            
            return text
    
    def recognize_batch(self, images: List[np.ndarray]) -> List[str]:
        """
        Пакетное распознавание нескольких изображений.
        
        Args:
            images: Список изображений
            
        Returns:
            Список распознанных текстов
        """
        results = []
        for img in images:
            text = self.recognize(img)
            results.append(text)
        return results


# Глобальный экземпляр сервиса (ленивая инициализация)
_crnn_service: Optional[CRNNService] = None


def get_crnn_service() -> CRNNService:
    """Получить глобальный экземпляр CRNN сервиса."""
    global _crnn_service
    if _crnn_service is None:
        _crnn_service = CRNNService()
    return _crnn_service



