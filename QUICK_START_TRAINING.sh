#!/bin/bash
# Быстрый старт обучения моделей

set -e

echo "🚀 Быстрый старт обучения моделей для Passport OCR"
echo "=================================================="

# Цвета для вывода
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 1. Проверка окружения
echo -e "\n${YELLOW}1. Проверка окружения...${NC}"
cd "$(dirname "$0")"

if [ ! -d "backend" ]; then
    echo "❌ Папка backend не найдена!"
    exit 1
fi

# 2. Создание виртуального окружения
echo -e "\n${YELLOW}2. Создание виртуального окружения...${NC}"
cd backend

if [ ! -d "venv" ]; then
    echo "Создаю виртуальное окружение..."
    python3.11 -m venv venv || python3 -m venv venv
fi

source venv/bin/activate || source venv/Scripts/activate

# 3. Установка зависимостей
echo -e "\n${YELLOW}3. Установка зависимостей...${NC}"
pip install --upgrade pip
pip install torch torchvision
pip install -r requirements.txt
pip install jupyter notebook matplotlib scikit-learn tqdm

# 4. Проверка датасета
echo -e "\n${YELLOW}4. Проверка датасета...${NC}"
cd ..
if [ ! -d "synthetic-dataset" ] || [ -z "$(ls -A synthetic-dataset 2>/dev/null)" ]; then
    echo "⚠️  Датасет не найден. Генерирую синтетические данные..."
    python backend/utils/synthetic_dataset_generator.py
else
    echo "✅ Датасет найден"
fi

# 5. Создание папок для моделей
echo -e "\n${YELLOW}5. Создание папок для моделей...${NC}"
mkdir -p backend/models/crnn
mkdir -p backend/models/unet

# 6. Инструкции по обучению
echo -e "\n${GREEN}✅ Окружение готово!${NC}"
echo -e "\n${YELLOW}Следующие шаги:${NC}"
echo ""
echo "1. Обучение CRNN модели:"
echo "   jupyter notebook notebooks/01_train_crnn_russian.ipynb"
echo ""
echo "2. Обучение U-Net модели (опционально):"
echo "   jupyter notebook notebooks/03_train_unet_lines.ipynb"
echo ""
echo "3. После обучения запустите систему:"
echo "   cd backend"
echo "   source venv/bin/activate"
echo "   export ENABLE_CRNN=true ENABLE_UNET=true ENABLE_GPU=true"
echo "   python run.py"
echo ""
echo "📚 Подробная инструкция: TRAINING_GUIDE.md"



