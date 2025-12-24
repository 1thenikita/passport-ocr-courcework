# Быстрый старт

## Предварительные требования

- Python 3.11+
- Node.js 20+
- Docker и Docker Compose (опционально)

## Вариант 1: Запуск через Docker (рекомендуется)

```bash
# Клонируйте репозиторий (если нужно)
cd passport-ocr-coursework

# Запустите все сервисы
docker-compose up -d

# Проверьте статус
docker-compose ps

# Просмотр логов
docker-compose logs -f
```

После запуска:
- Backend: http://localhost:8000
- Frontend (Nuxt): http://localhost:3000
- API Docs: http://localhost:8000/docs

## Вариант 2: Локальный запуск

### Backend

```bash
cd backend

# Создайте виртуальное окружение
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Установите зависимости
pip install -r requirements.txt

# Запустите сервер
python run.py
# или
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend (Nuxt)

```bash
cd frontend-nuxt

# Установите зависимости
npm install

# Запустите dev сервер
npm run dev
```

Откройте http://localhost:3000

## Генерация синтетического датасета

```bash
cd backend
python utils/synthetic_dataset_generator.py --count 5000 --output ../synthetic-dataset
```

## Обучение модели

1. Убедитесь, что синтетический датасет сгенерирован
2. Откройте ноутбук:
   ```bash
   jupyter notebook notebooks/01_train_crnn_russian.ipynb
   ```
3. Запустите все ячейки
4. Обученная модель сохранится в `backend/models/custom_crnn_russian.pth`

## Тестирование API

```bash
# Проверка здоровья сервиса
curl http://localhost:8000/health

# Загрузка изображения
curl -X POST "http://localhost:8000/api/v1/ocr/process" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@path/to/passport.jpg"

# Получение результата
curl "http://localhost:8000/api/v1/ocr/result/{result_id}"
```

## Структура проекта

```
passport-ocr-coursework/
├── backend/           # FastAPI backend
├── frontend-nuxt/     # Nuxt 4 frontend
├── frontend-mudblazor/# Blazor frontend
├── notebooks/        # Jupyter notebooks
└── synthetic-dataset/ # Синтетический датасет
```

## Устранение неполадок

### Backend не запускается

- Проверьте, что Python 3.11+ установлен
- Убедитесь, что все зависимости установлены: `pip install -r requirements.txt`
- Проверьте, что порт 8000 свободен

### Frontend не подключается к API

- Проверьте, что backend запущен на порту 8000
- Убедитесь, что CORS настроен правильно
- Проверьте переменную окружения `NUXT_PUBLIC_API_URL`

### Ошибки при обучении модели

- Убедитесь, что синтетический датасет сгенерирован
- Проверьте наличие GPU (опционально, но рекомендуется)
- Увеличьте batch size, если не хватает памяти

## Дополнительная информация

См. [README.md](README.md) для полной документации.

