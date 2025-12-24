.PHONY: help install dev backend frontend docker-up docker-down clean

help:
	@echo "Доступные команды:"
	@echo "  make install    - Установить все зависимости"
	@echo "  make dev        - Запустить dev окружение (backend + frontend)"
	@echo "  make backend    - Запустить только backend"
	@echo "  make frontend   - Запустить только frontend"
	@echo "  make docker-up  - Запустить через Docker Compose"
	@echo "  make docker-down- Остановить Docker Compose"
	@echo "  make clean      - Очистить временные файлы"

install:
	@echo "Установка зависимостей backend..."
	cd backend && pip install -r requirements.txt
	@echo "Установка зависимостей frontend..."
	cd frontend-nuxt && npm install

dev: backend frontend

backend:
	@echo "Запуск backend на http://localhost:8000"
	cd backend && python run.py

frontend:
	@echo "Запуск frontend на http://localhost:3000"
	cd frontend-nuxt && npm run dev

docker-up:
	@echo "Запуск через Docker Compose..."
	docker-compose up -d
	@echo "Backend: http://localhost:8000"
	@echo "Frontend: http://localhost:3000"

docker-down:
	@echo "Остановка Docker Compose..."
	docker-compose down

clean:
	@echo "Очистка временных файлов..."
	find . -type d -name "__pycache__" -exec rm -r {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	find . -type d -name ".pytest_cache" -exec rm -r {} + 2>/dev/null || true
	find . -type d -name ".mypy_cache" -exec rm -r {} + 2>/dev/null || true
	find . -type d -name ".ruff_cache" -exec rm -r {} + 2>/dev/null || true
	rm -rf frontend-nuxt/.nuxt frontend-nuxt/.output frontend-nuxt/node_modules/.cache

generate-dataset:
	@echo "Генерация синтетического датасета..."
	cd backend && python utils/synthetic_dataset_generator.py --count 5000 --output ../synthetic-dataset

train-model:
	@echo "Откройте ноутбук для обучения модели:"
	@echo "jupyter notebook notebooks/01_train_crnn_russian.ipynb"

