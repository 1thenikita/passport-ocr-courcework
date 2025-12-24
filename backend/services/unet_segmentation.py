"""
U-Net сервис для сегментации строк и слов в паспортах.

Основан на архитектуре из U-Net_OCR репозитория:
https://github.com/vanya-robot/U-Net_OCR

U-Net используется для:
1. Сегментации строк текста из изображения паспорта
2. Сегментации отдельных слов из строк (опционально)
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import List, Optional, Tuple

import cv2
import numpy as np
import torch
import torch.nn as nn
from PIL import Image

BACKEND_DIR = Path(__file__).resolve().parent.parent
MODELS_DIR = BACKEND_DIR / "models"
UNET_LINES_MODEL_PATH = MODELS_DIR / "unet" / "unet_lines.pth"
UNET_WORDS_MODEL_PATH = MODELS_DIR / "unet" / "unet_words.pth"


class UNet(nn.Module):
    """
    U-Net архитектура для сегментации.
    
    Классическая U-Net архитектура с encoder-decoder структурой
    для бинарной сегментации (текст/фон).
    """
    
    def __init__(self, in_channels: int = 3, out_channels: int = 1):
        super().__init__()
        
        # Encoder (downsampling path)
        self.enc1 = self._conv_block(in_channels, 64)
        self.enc2 = self._conv_block(64, 128)
        self.enc3 = self._conv_block(128, 256)
        self.enc4 = self._conv_block(256, 512)
        
        # Bottleneck
        self.bottleneck = self._conv_block(512, 1024)
        
        # Decoder (upsampling path)
        self.up4 = nn.ConvTranspose2d(1024, 512, 2, stride=2)
        self.dec4 = self._conv_block(1024, 512)
        
        self.up3 = nn.ConvTranspose2d(512, 256, 2, stride=2)
        self.dec3 = self._conv_block(512, 256)
        
        self.up2 = nn.ConvTranspose2d(256, 128, 2, stride=2)
        self.dec2 = self._conv_block(256, 128)
        
        self.up1 = nn.ConvTranspose2d(128, 64, 2, stride=2)
        self.dec1 = self._conv_block(128, 64)
        
        # Final layer
        self.final = nn.Conv2d(64, out_channels, 1)
        
        self.pool = nn.MaxPool2d(2, 2)
        
    def _conv_block(self, in_channels: int, out_channels: int) -> nn.Module:
        """Блок свёрток с BatchNorm и ReLU."""
        return nn.Sequential(
            nn.Conv2d(in_channels, out_channels, 3, padding=1),
            nn.BatchNorm2d(out_channels),
            nn.ReLU(inplace=True),
            nn.Conv2d(out_channels, out_channels, 3, padding=1),
            nn.BatchNorm2d(out_channels),
            nn.ReLU(inplace=True),
        )
    
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # Encoder
        enc1 = self.enc1(x)
        enc2 = self.enc2(self.pool(enc1))
        enc3 = self.enc3(self.pool(enc2))
        enc4 = self.enc4(self.pool(enc3))
        
        # Bottleneck
        bottleneck = self.bottleneck(self.pool(enc4))
        
        # Decoder with skip connections
        dec4 = self.up4(bottleneck)
        dec4 = torch.cat([dec4, enc4], dim=1)
        dec4 = self.dec4(dec4)
        
        dec3 = self.up3(dec4)
        dec3 = torch.cat([dec3, enc3], dim=1)
        dec3 = self.dec3(dec3)
        
        dec2 = self.up2(dec3)
        dec2 = torch.cat([dec2, enc2], dim=1)
        dec2 = self.dec2(dec2)
        
        dec1 = self.up1(dec2)
        dec1 = torch.cat([dec1, enc1], dim=1)
        dec1 = self.dec1(dec1)
        
        # Final layer
        output = self.final(dec1)
        
        return torch.sigmoid(output)


class UNetSegmentationService:
    """
    Сервис для сегментации строк и слов с использованием U-Net.
    
    Использование:
        service = UNetSegmentationService()
        lines = service.segment_lines(image)
        words = service.segment_words(line_image)
    """
    
    def __init__(
        self,
        lines_model_path: Optional[Path] = None,
        words_model_path: Optional[Path] = None,
        device: Optional[str] = None,
    ):
        """
        Инициализация U-Net сервиса.
        
        Args:
            lines_model_path: Путь к модели для сегментации строк
            words_model_path: Путь к модели для сегментации слов
            device: Устройство для вычислений ('cpu', 'cuda', 'mps')
        """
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
        
        lines_model_path = lines_model_path or UNET_LINES_MODEL_PATH
        words_model_path = words_model_path or UNET_WORDS_MODEL_PATH
        
        # Инициализация модели для строк
        self.lines_model = UNet(in_channels=3, out_channels=1)
        if lines_model_path.exists():
            try:
                checkpoint = torch.load(lines_model_path, map_location=self.device)
                if isinstance(checkpoint, dict) and "model_state_dict" in checkpoint:
                    self.lines_model.load_state_dict(checkpoint["model_state_dict"])
                else:
                    self.lines_model.load_state_dict(checkpoint)
                self.lines_model.eval()
                print(f"✅ U-Net модель для строк загружена из {lines_model_path}")
            except Exception as e:
                print(f"⚠️  Не удалось загрузить U-Net модель для строк: {e}")
                self.lines_model = None
        else:
            print(f"⚠️  U-Net модель для строк не найдена: {lines_model_path}")
            self.lines_model = None
        
        if self.lines_model:
            self.lines_model.to(self.device)
            self.lines_model.eval()
        
        # Инициализация модели для слов (опционально)
        self.words_model = UNet(in_channels=3, out_channels=1)
        if words_model_path.exists():
            try:
                checkpoint = torch.load(words_model_path, map_location=self.device)
                if isinstance(checkpoint, dict) and "model_state_dict" in checkpoint:
                    self.words_model.load_state_dict(checkpoint["model_state_dict"])
                else:
                    self.words_model.load_state_dict(checkpoint)
                self.words_model.eval()
                print(f"✅ U-Net модель для слов загружена из {words_model_path}")
            except Exception as e:
                print(f"⚠️  Не удалось загрузить U-Net модель для слов: {e}")
                self.words_model = None
        else:
            self.words_model = None
        
        if self.words_model:
            self.words_model.to(self.device)
            self.words_model.eval()
    
    def preprocess_image(self, image: np.ndarray, target_size: Optional[Tuple[int, int]] = None) -> torch.Tensor:
        """
        Предобработка изображения для U-Net.
        
        Args:
            image: Изображение в формате numpy array (H, W, 3)
            target_size: Целевой размер (width, height). Если None, используется исходный размер.
            
        Returns:
            Тензор в формате (1, 3, H, W) для модели
        """
        # Конвертация в RGB, если нужно
        if len(image.shape) == 2:
            image = cv2.cvtColor(image, cv2.COLOR_GRAY2RGB)
        elif image.shape[2] == 4:
            image = cv2.cvtColor(image, cv2.COLOR_RGBA2RGB)
        
        # Resize, если указан целевой размер
        if target_size:
            image = cv2.resize(image, target_size, interpolation=cv2.INTER_LINEAR)
        
        # Нормализация
        image = image.astype(np.float32) / 255.0
        image = (image - 0.5) / 0.5  # Normalize to [-1, 1]
        
        # Преобразование в тензор
        tensor = torch.from_numpy(image).permute(2, 0, 1).unsqueeze(0)  # (1, 3, H, W)
        
        return tensor.to(self.device)
    
    def postprocess_mask(self, mask: torch.Tensor, original_size: Tuple[int, int]) -> np.ndarray:
        """
        Постобработка маски сегментации.
        
        Args:
            mask: Выход модели (1, 1, H, W)
            original_size: Исходный размер изображения (width, height)
            
        Returns:
            Бинарная маска в формате numpy array (H, W)
        """
        # Перемещение на CPU и преобразование в numpy
        mask = mask.squeeze().cpu().numpy()
        
        # Бинаризация (порог 0.5)
        mask = (mask > 0.5).astype(np.uint8) * 255
        
        # Resize до исходного размера, если нужно
        if mask.shape != original_size[::-1]:  # (H, W) vs (W, H)
            mask = cv2.resize(mask, original_size, interpolation=cv2.INTER_NEAREST)
        
        return mask
    
    def segment_lines(self, image: np.ndarray) -> List[np.ndarray]:
        """
        Сегментация строк текста из изображения.
        
        Args:
            image: Изображение паспорта в формате numpy array
            
        Returns:
            Список изображений строк текста
        """
        if self.lines_model is None:
            # Fallback: простая сегментация по горизонтальным проекциям
            return self._fallback_line_segmentation(image)
        
        original_size = (image.shape[1], image.shape[0])  # (width, height)
        
        # Предобработка
        # U-Net работает лучше на изображениях фиксированного размера
        # Используем размер, кратный 32 для лучшей работы U-Net
        h, w = image.shape[:2]
        target_w = ((w // 32) + 1) * 32
        target_h = ((h // 32) + 1) * 32
        
        tensor = self.preprocess_image(image, target_size=(target_w, target_h))
        
        # Сегментация
        with torch.no_grad():
            mask = self.lines_model(tensor)
        
        # Постобработка
        mask = self.postprocess_mask(mask, original_size)
        
        # Извлечение строк из маски
        lines = self._extract_lines_from_mask(image, mask)
        
        return lines
    
    def segment_words(self, line_image: np.ndarray) -> List[np.ndarray]:
        """
        Сегментация слов из строки текста.
        
        Args:
            line_image: Изображение строки текста
            
        Returns:
            Список изображений слов
        """
        if self.words_model is None:
            # Fallback: простая сегментация по вертикальным проекциям
            return self._fallback_word_segmentation(line_image)
        
        original_size = (line_image.shape[1], line_image.shape[0])
        
        # Предобработка
        h, w = line_image.shape[:2]
        target_w = ((w // 32) + 1) * 32
        target_h = ((h // 32) + 1) * 32
        
        tensor = self.preprocess_image(line_image, target_size=(target_w, target_h))
        
        # Сегментация
        with torch.no_grad():
            mask = self.words_model(tensor)
        
        # Постобработка
        mask = self.postprocess_mask(mask, original_size)
        
        # Извлечение слов из маски
        words = self._extract_words_from_mask(line_image, mask)
        
        return words
    
    def _extract_lines_from_mask(self, image: np.ndarray, mask: np.ndarray) -> List[np.ndarray]:
        """Извлечение строк из маски сегментации."""
        # Нахождение контуров
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        lines = []
        for contour in contours:
            x, y, w, h = cv2.boundingRect(contour)
            if h > 10 and w > 20:  # Фильтрация маленьких областей
                line = image[y:y+h, x:x+w]
                lines.append(line)
        
        # Сортировка по вертикальной позиции
        lines.sort(key=lambda line: cv2.boundingRect(cv2.findContours(
            cv2.cvtColor(line, cv2.COLOR_RGB2GRAY) if len(line.shape) == 3 else line,
            cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
        )[0][0] if len(cv2.findContours(
            cv2.cvtColor(line, cv2.COLOR_RGB2GRAY) if len(line.shape) == 3 else line,
            cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
        )[0]) > 0 else (0, 0, 0, 0))[1])
        
        return lines
    
    def _extract_words_from_mask(self, line_image: np.ndarray, mask: np.ndarray) -> List[np.ndarray]:
        """Извлечение слов из маски сегментации."""
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        words = []
        for contour in contours:
            x, y, w, h = cv2.boundingRect(contour)
            if w > 5 and h > 5:  # Фильтрация маленьких областей
                word = line_image[y:y+h, x:x+w]
                words.append(word)
        
        # Сортировка по горизонтальной позиции
        words.sort(key=lambda word: cv2.boundingRect(cv2.findContours(
            cv2.cvtColor(word, cv2.COLOR_RGB2GRAY) if len(word.shape) == 3 else word,
            cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
        )[0][0] if len(cv2.findContours(
            cv2.cvtColor(word, cv2.COLOR_RGB2GRAY) if len(word.shape) == 3 else word,
            cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
        )[0]) > 0 else (0, 0, 0, 0))[0])
        
        return words
    
    def _fallback_line_segmentation(self, image: np.ndarray) -> List[np.ndarray]:
        """Простая сегментация строк по горизонтальным проекциям (fallback)."""
        gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY) if len(image.shape) == 3 else image
        
        # Бинаризация
        _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
        
        # Горизонтальная проекция
        h_projection = np.sum(binary, axis=1)
        
        # Нахождение строк
        lines = []
        in_line = False
        line_start = 0
        
        for i, val in enumerate(h_projection):
            if val > 0 and not in_line:
                line_start = i
                in_line = True
            elif val == 0 and in_line:
                line_height = i - line_start
                if line_height > 10:  # Минимальная высота строки
                    line = image[line_start:i, :]
                    lines.append(line)
                in_line = False
        
        if in_line:
            line = image[line_start:, :]
            lines.append(line)
        
        return lines
    
    def _fallback_word_segmentation(self, line_image: np.ndarray) -> List[np.ndarray]:
        """Простая сегментация слов по вертикальным проекциям (fallback)."""
        gray = cv2.cvtColor(line_image, cv2.COLOR_RGB2GRAY) if len(line_image.shape) == 3 else line_image
        
        # Бинаризация
        _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
        
        # Вертикальная проекция
        v_projection = np.sum(binary, axis=0)
        
        # Нахождение слов
        words = []
        in_word = False
        word_start = 0
        
        for i, val in enumerate(v_projection):
            if val > 0 and not in_word:
                word_start = i
                in_word = True
            elif val == 0 and in_word:
                word_width = i - word_start
                if word_width > 5:  # Минимальная ширина слова
                    word = line_image[:, word_start:i]
                    words.append(word)
                in_word = False
        
        if in_word:
            word = line_image[:, word_start:]
            words.append(word)
        
        return words


# Глобальный экземпляр сервиса (ленивая инициализация)
_unet_service: Optional[UNetSegmentationService] = None


def get_unet_service() -> UNetSegmentationService:
    """Получить глобальный экземпляр U-Net сервиса."""
    global _unet_service
    if _unet_service is None:
        _unet_service = UNetSegmentationService()
    return _unet_service



