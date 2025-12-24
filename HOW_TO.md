# Как всё сделать - Пошаговая инструкция

## 🎯 Цель

Обучить CRNN и U-Net модели для улучшения качества распознавания паспортов РФ.

---

## 📝 Шаг 1: Подготовка (5 минут)

### Вариант A: Автоматическая подготовка

```bash
cd passport-ocr-coursework
./QUICK_START_TRAINING.sh
```

### Вариант B: Ручная подготовка

```bash
# 1. Перейдите в папку проекта
cd passport-ocr-coursework/backend

# 2. Создайте виртуальное окружение
python3.11 -m venv venv
source venv/bin/activate  # На Windows: venv\Scripts\activate

# 3. Установите зависимости
pip install --upgrade pip
pip install torch torchvision
pip install -r requirements.txt
pip install jupyter notebook matplotlib scikit-learn tqdm

# 4. Вернитесь в корень проекта
cd ..
```

---

## 📝 Шаг 2: Генерация датасета (10-30 минут)

```bash
# Если датасета нет, сгенерируйте его
python backend/utils/synthetic_dataset_generator.py

# Проверьте результат
ls synthetic-dataset/
# Должны быть файлы: *.png и metadata.json
```

**Что должно быть**:
- Минимум 5000 изображений паспортов
- Файл `metadata.json` с разметкой

---

## 📝 Шаг 3: Обучение CRNN модели (2-4 часа на GPU, 8-12 часов на CPU)

### 3.1 Откройте ноутбук

```bash
# Убедитесь, что виртуальное окружение активировано
source backend/venv/bin/activate

# Запустите Jupyter
jupyter notebook notebooks/01_train_crnn_russian.ipynb
```

### 3.2 Запустите все ячейки

В Jupyter:
1. Нажмите `Cell` → `Run All`
2. Или запускайте ячейки по одной (`Shift+Enter`)

### 3.3 Дождитесь завершения

**Что происходит**:
- Загружается датасет
- Создаётся CRNN модель
- Идёт обучение (50 эпох или до достижения 96% точности)
- Сохраняется лучшая модель в `backend/models/custom_crnn_russian.pth`

**Ожидаемый результат**:
```
✅ Сохранена лучшая модель (Val Acc: 0.96XX)
Обучение завершено! Лучшая валидационная точность: 0.96XX
```

### 3.4 Проверьте результат

```bash
# Проверьте, что модель сохранена
ls -lh backend/models/custom_crnn_russian.pth

# Должен быть файл размером ~50-100 МБ
```

---

## 📝 Шаг 4: Обучение U-Net модели (опционально, 1-2 часа)

### 4.1 Подготовка масок

Сначала нужно создать маски строк для обучения U-Net:

```python
# Создайте скрипт scripts/prepare_unet_data.py
import cv2
import numpy as np
from pathlib import Path
import json

dataset_dir = Path('synthetic-dataset')
masks_dir = dataset_dir / 'masks'
masks_dir.mkdir(exist_ok=True)

# Загрузите metadata
with open(dataset_dir / 'metadata.json', 'r') as f:
    metadata = json.load(f)

for item in metadata:
    img_path = dataset_dir / item['image']
    mask_path = masks_dir / f"{Path(item['image']).stem}_mask.png"
    
    # Простая генерация маски на основе координат текста
    # (упрощённый вариант - в реальности нужна точная разметка)
    img = cv2.imread(str(img_path))
    h, w = img.shape[:2]
    mask = np.zeros((h, w), dtype=np.uint8)
    
    # Пример: создаём маску для верхней трети (где обычно ФИО)
    mask[:h//3, :] = 255
    
    cv2.imwrite(str(mask_path), mask)
```

### 4.2 Обучение U-Net

```bash
# Создайте ноутбук (см. TRAINING_GUIDE.md раздел 3)
jupyter notebook notebooks/03_train_unet_lines.ipynb
```

**Или используйте fallback метод** (U-Net будет работать без обученной модели, используя проекции).

---

## 📝 Шаг 5: Интеграция моделей (1 минута)

### 5.1 Переименуйте модель CRNN (если нужно)

```bash
# Если модель сохранена как custom_crnn_russian.pth
mv backend/models/custom_crnn_russian.pth backend/models/crnn/crnn_russian_passport.pth

# Или создайте симлинк
ln -s backend/models/custom_crnn_russian.pth backend/models/crnn/crnn_russian_passport.pth
```

### 5.2 Проверьте структуру

```bash
tree backend/models/
# Должно быть:
# backend/models/
# ├── crnn/
# │   └── crnn_russian_passport.pth  ✅
# └── unet/
#     └── unet_lines.pth  (опционально)
```

---

## 📝 Шаг 6: Запуск системы (2 минуты)

### Вариант A: Docker

```bash
# Обновите docker-compose.yml
# Установите ENABLE_CRNN=true и ENABLE_UNET=true

# Пересоберите и запустите
docker compose down
docker compose build backend
docker compose up -d

# Проверьте логи
docker compose logs backend | grep -E "(CRNN|U-Net|✅)"
```

### Вариант B: Локальный запуск (рекомендуется для Mac M1)

```bash
cd backend
source venv/bin/activate

# Установите переменные окружения
export ENABLE_CRNN=true
export ENABLE_UNET=true  # или false, если модель не обучена
export ENABLE_GPU=true
export API_PORT=8001

# Запустите сервер
python run.py
```

**Ожидаемый вывод**:
```
✅ CRNN модель загружена из backend/models/crnn/crnn_russian_passport.pth
✅ CRNN сервис инициализирован
✅ U-Net сервис инициализирован  # или fallback метод
INFO:     Uvicorn running on http://0.0.0.0:8001
```

---

## 📝 Шаг 7: Проверка работы (2 минуты)

### 7.1 Тест API

```bash
# Проверка health
curl http://localhost:8001/health

# Тест распознавания
curl -X POST http://localhost:8001/api/v1/ocr/process \
  -F "file=@test_passport.jpg" \
  | jq .
```

### 7.2 Проверка точности

Сравните результаты:

**До обучения**:
- ФИО: ~85%
- Даты: ~80%

**После обучения**:
- ФИО: ~95%+
- Даты: ~92%+

---

## 🎯 Краткая версия (для опытных)

```bash
# 1. Подготовка
cd passport-ocr-coursework
./QUICK_START_TRAINING.sh

# 2. Обучение CRNN
jupyter notebook notebooks/01_train_crnn_russian.ipynb
# Запустите все ячейки, дождитесь завершения

# 3. Переименование модели
mv backend/models/custom_crnn_russian.pth backend/models/crnn/crnn_russian_passport.pth

# 4. Запуск
cd backend
source venv/bin/activate
export ENABLE_CRNN=true ENABLE_GPU=true
python run.py

# 5. Тест
curl -X POST http://localhost:8001/api/v1/ocr/process -F "file=@test.jpg"
```

---

## ❓ Частые проблемы

### Проблема: "Модель не найдена"
**Решение**: Проверьте путь и имя файла:
```bash
ls -lh backend/models/crnn/
# Должен быть файл crnn_russian_passport.pth
```

### Проблема: "CUDA out of memory"
**Решение**: Уменьшите batch_size в ноутбуке:
```python
batch_size = 16  # вместо 32
```

### Проблема: "Низкая точность"
**Решение**:
- Увеличьте количество эпох
- Проверьте качество датасета
- Увеличьте размер датасета (10000+ изображений)

### Проблема: "U-Net не работает"
**Решение**: Это нормально! U-Net использует fallback метод (проекции), если модель не обучена. Это всё равно улучшает результаты.

---

## 📚 Дополнительные ресурсы

- `TRAINING_GUIDE.md` - Подробное руководство с кодом
- `CRNN_INTEGRATION.md` - Детали по CRNN
- `UNET_INTEGRATION.md` - Детали по U-Net
- `INTEGRATION_SUMMARY.md` - Общий обзор

---

## ✅ Чеклист готовности

- [ ] Виртуальное окружение создано
- [ ] Зависимости установлены
- [ ] Датасет сгенерирован (5000+ изображений)
- [ ] CRNN модель обучена и сохранена
- [ ] Модель находится в `backend/models/crnn/crnn_russian_passport.pth`
- [ ] Система запущена с `ENABLE_CRNN=true`
- [ ] API отвечает на запросы
- [ ] Точность улучшилась

**Готово! 🎉**



