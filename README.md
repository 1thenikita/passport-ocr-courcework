# Распознавание паспортных данных гражданина РФ

Курсовая работа по разработке модели машинного обучения для распознавания и извлечения паспортных данных с последующим развёртыванием в веб-приложении.

## 🚀 Быстрый старт

### 🎓 Обучение моделей (для улучшения точности)

Для достижения точности >95% рекомендуется обучить CRNN модель:

```bash
# 1. Автоматическая подготовка окружения
./QUICK_START_TRAINING.sh

# 2. Обучение CRNN (откройте ноутбук)
jupyter notebook notebooks/01_train_crnn_russian.ipynb
# Запустите все ячейки, дождитесь завершения (2-4 часа на GPU)

# 3. После обучения запустите систему
cd backend
source venv/bin/activate
export ENABLE_CRNN=true ENABLE_GPU=true
python run.py
```

📚 **Подробная инструкция**: [`HOW_TO.md`](HOW_TO.md) - пошаговое руководство  
📖 **Детальное руководство**: [`TRAINING_GUIDE.md`](TRAINING_GUIDE.md) - с кодом и примерами

---

### Требования

- Docker и Docker Compose
- Python 3.11+ (для локальной разработки)
- Node.js 20+ (для локальной разработки фронтенда)

### Запуск через Docker Compose (рекомендуется)

```bash
# Клонируйте репозиторий
git clone <repository-url>
cd passport-ocr-coursework

# Запустите все сервисы
docker-compose up -d

# Проверьте статус
docker-compose ps
```

После запуска:
- **Backend API**: http://localhost:8000
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **Frontend (Nuxt)**: http://localhost:3000

### Локальная разработка

#### Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

#### Frontend (Nuxt)

```bash
cd frontend-nuxt
npm install
npm run dev
```

#### Frontend (Blazor)

```bash
cd frontend-mudblazor
dotnet restore
dotnet run
```

## 📁 Структура проекта

```
passport-ocr-coursework/
├── backend/              # FastAPI backend
│   ├── main.py          # Точка входа
│   ├── routers/         # API роутеры
│   ├── services/        # OCR сервисы
│   ├── schemas/         # Pydantic схемы
│   ├── models/          # Обученные модели
│   └── utils/           # Утилиты
├── frontend-nuxt/       # Nuxt 4 фронтенд
├── frontend-mudblazor/  # Blazor Server с MudBlazor
├── notebooks/           # Jupyter ноутбуки для обучения
├── synthetic-dataset/   # Синтетический датасет
└── docker-compose.yml   # Оркестрация сервисов
```

## 🔧 Функционал

1. **Загрузка изображения** — поддержка JPG, PNG, PDF
2. **Автоматическое выравнивание** — OpenCV перспективное преобразование
3. **Распознавание текста** — EasyOCR + PaddleOCR + дообученный CRNN
4. **Постобработка** — исправление ошибок через regex и словари
5. **Извлечение полей**:
   - ФИО
   - Серия и номер
   - Дата рождения
   - Код подразделения
   - Дата выдачи
   - Кем выдан
   - Адрес регистрации
6. **Сохранение результатов** — JSON с уникальным ID

## 📊 Модели

- **EasyOCR** (русский язык) — базовая модель
- **PaddleOCR** (русский язык) — альтернативная модель для сравнения
- **Custom CRNN** (PyTorch) — дообученная на синтетических данных

## 🧪 Обучение модели

```bash
# Генерация синтетического датасета
cd backend
python utils/synthetic_dataset_generator.py --count 5000 --output ../synthetic-dataset

# Обучение CRNN (см. notebooks/01_train_crnn_russian.ipynb)
jupyter notebook notebooks/01_train_crnn_russian.ipynb
```

## 📝 API Документация

После запуска backend доступна документация:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

### Основные endpoints

- `POST /api/v1/ocr/process` — обработка изображения
- `GET /api/v1/ocr/result/{id}` — получение результата
- `GET /health` — проверка здоровья сервиса

## 🐳 Docker

### Сборка образов

```bash
# Backend
docker build -t passport-ocr-backend ./backend

# Frontend Nuxt
docker build -t passport-ocr-frontend-nuxt ./frontend-nuxt
```

## 📚 Дополнительные материалы

- `coursework_report.docx` — текст курсовой работы
- `notebooks/` — ноутбуки для обучения и анализа
- `synthetic-dataset/` — синтетический датасет паспортов

## 🔒 Безопасность

⚠️ **Важно**: Данный проект предназначен только для учебных целей. Не используйте в продакшене без дополнительных мер безопасности.

## 📄 Лицензия

Учебный проект для БГИТУ, 2025.

## 👨‍💻 Автор

Курсовая работа по дисциплине "Машинное обучение"

---

**Для защиты курсовой работы**: см. `coursework_report.docx` и презентацию.


