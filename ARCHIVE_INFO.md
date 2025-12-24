# Информация об архиве проекта

## 📦 Созданные архивы

Архивы проекта созданы в родительской директории:

- **`passport-ocr-coursework-archive.tar.gz`** - архив в формате tar.gz (Linux/Mac)
- **`passport-ocr-coursework-archive.zip`** - архив в формате zip (Windows/Linux/Mac)

## 📋 Что включено в архив

✅ **Весь исходный код**:
- Backend (FastAPI, Python)
- Frontend Nuxt (Vue.js, TypeScript)
- Frontend Blazor (C#)
- Jupyter ноутбуки для обучения
- Конфигурационные файлы

✅ **Документация**:
- README.md
- Инструкции по обучению моделей
- Документация по интеграции компонентов

✅ **Конфигурация**:
- docker-compose.yml
- Dockerfile'ы
- requirements.txt
- package.json
- nuxt.config.ts

## ❌ Что исключено из архива

🚫 **Зависимости** (можно установить заново):
- `node_modules/` - зависимости Node.js
- `venv/` - виртуальное окружение Python
- `__pycache__/` - кэш Python

🚫 **Сгенерированные файлы**:
- `.next/`, `.nuxt/`, `.output/` - сгенерированные файлы Nuxt
- `*.log` - логи

🚫 **Большие файлы**:
- `backend/models/easyocr/` - модели EasyOCR (загружаются автоматически)
- `backend/models/crnn/*.pth` - обученные CRNN модели (нужно обучить)
- `backend/models/unet/*.pth` - обученные U-Net модели (нужно обучить)
- `synthetic-dataset/*.png`, `*.jpg` - изображения датасета (можно сгенерировать)
- `backend/results/*.json` - результаты распознавания

🚫 **Системные файлы**:
- `.git/` - история Git
- `.DS_Store`, `Thumbs.db` - системные файлы
- `.ipynb_checkpoints/` - кэш Jupyter

## 📥 Распаковка архива

### tar.gz (Linux/Mac):
```bash
tar -xzf passport-ocr-coursework-archive.tar.gz
cd passport-ocr-coursework
```

### zip (Windows/Linux/Mac):
```bash
unzip passport-ocr-coursework-archive.zip
cd passport-ocr-coursework
```

## 🚀 Восстановление проекта после распаковки

### 1. Backend:
```bash
cd backend
python3.11 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Frontend Nuxt:
```bash
cd frontend-nuxt
npm install
```

### 3. Запуск:
```bash
# Docker
docker compose up -d

# Или локально
cd backend && python run.py
```

## 📊 Размер архива

Архив содержит только исходный код и конфигурацию, без зависимостей и больших файлов.

**Ожидаемый размер**: 1-5 МБ (зависит от количества документации)

## ⚠️ Важно

После распаковки:
1. Установите зависимости (см. выше)
2. Сгенерируйте датасет: `python backend/utils/synthetic_dataset_generator.py`
3. Обучите модели (см. `HOW_TO.md`)
4. Запустите систему

## 📝 Создание нового архива

Для создания нового архива используйте:

```bash
# tar.gz
cd ..
tar -czf passport-ocr-coursework-archive.tar.gz \
  --exclude='node_modules' \
  --exclude='__pycache__' \
  --exclude='venv' \
  --exclude='.git' \
  passport-ocr-coursework

# zip
cd ..
zip -r passport-ocr-coursework-archive.zip passport-ocr-coursework \
  -x "passport-ocr-coursework/node_modules/*" \
  -x "passport-ocr-coursework/__pycache__/*" \
  -x "passport-ocr-coursework/venv/*" \
  -x "passport-ocr-coursework/.git/*"
```


