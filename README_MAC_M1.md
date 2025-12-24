# Запуск на Mac M1/M2 с GPU (MPS)

## Особенности Mac M1/M2

Mac M1/M2 использует Apple Silicon с GPU через Metal Performance Shaders (MPS), а не CUDA.

## Локальный запуск (рекомендуется для Mac M1)

Для лучшей производительности на Mac M1 рекомендуется запускать backend локально, а не в Docker:

### 1. Установка зависимостей

```bash
cd backend

# Создайте виртуальное окружение
python3.11 -m venv venv
source venv/bin/activate

# Установите PyTorch с поддержкой MPS
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
# Или для MPS:
pip install torch torchvision

# Установите остальные зависимости
pip install -r requirements.txt
```

### 2. Настройка переменных окружения

Создайте файл `.env` в папке `backend/`:
```bash
ENABLE_GPU=true
ENABLE_PADDLE_OCR=false  # PaddleOCR лучше работает на CPU на Mac
API_PORT=8001
```

### 3. Запуск

```bash
python run.py
```

## Docker запуск (альтернатива)

Если всё же хотите использовать Docker:

```bash
# Сборка для ARM64 (Mac M1)
docker buildx build --platform linux/arm64 -t passport-ocr-backend ./backend

# Запуск
docker compose up -d
```

## Проверка использования GPU

В логах backend вы должны увидеть:
```
Using MPS (Apple Silicon GPU)
```

Или проверьте через Python:
```python
import torch
print(f"MPS available: {torch.backends.mps.is_available()}")
print(f"MPS built: {torch.backends.mps.is_built()}")
```

## Производительность

- **EasyOCR с MPS**: в 2-3 раза быстрее чем CPU
- **PaddleOCR**: рекомендуется использовать на CPU на Mac M1 (MPS не поддерживается)

## Оптимизация

Для лучшей производительности на Mac M1:
1. Используйте только EasyOCR (`ENABLE_PADDLE_OCR=false`)
2. Запускайте локально, а не в Docker
3. Убедитесь, что установлен PyTorch с поддержкой MPS



