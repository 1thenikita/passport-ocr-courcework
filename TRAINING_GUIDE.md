# Полное руководство по обучению и запуску системы

## 📋 Содержание

1. [Подготовка окружения](#1-подготовка-окружения)
2. [Обучение CRNN модели](#2-обучение-crnn-модели)
3. [Обучение U-Net модели](#3-обучение-u-net-модели)
4. [Интеграция обученных моделей](#4-интеграция-обученных-моделей)
5. [Запуск системы](#5-запуск-системы)
6. [Проверка работы](#6-проверка-работы)

---

## 1. Подготовка окружения

### 1.1 Установка зависимостей

```bash
cd passport-ocr-coursework/backend

# Создайте виртуальное окружение
python3.11 -m venv venv
source venv/bin/activate  # На Windows: venv\Scripts\activate

# Установите зависимости для обучения
pip install torch torchvision
pip install -r requirements.txt
pip install jupyter notebook matplotlib scikit-learn tqdm
```

### 1.2 Подготовка датасета

Убедитесь, что у вас есть синтетические паспорта:

```bash
# Проверьте наличие датасета
ls synthetic-dataset/

# Если датасета нет, запустите генератор
python backend/utils/synthetic_dataset_generator.py
```

**Требования к датасету**:
- Минимум 5000 изображений паспортов
- Разметка в формате JSON или TXT
- Разделение на train/val/test (80/10/10)

---

## 2. Обучение CRNN модели

### 2.1 Создание ноутбука для обучения

Создайте файл `notebooks/01_train_crnn_russian.ipynb`:

```python
# Ячейка 1: Импорты
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import Dataset, DataLoader
from PIL import Image
import numpy as np
import cv2
import json
from pathlib import Path
from tqdm import tqdm
import matplotlib.pyplot as plt

# Импорт CRNN модели
import sys
sys.path.append('../backend')
from services.crnn_service import CRNN

# Ячейка 2: Настройки
DEVICE = 'cuda' if torch.cuda.is_available() else 'mps' if hasattr(torch.backends, 'mps') and torch.backends.mps.is_available() else 'cpu'
BATCH_SIZE = 32
EPOCHS = 50
LEARNING_RATE = 0.001
IMG_HEIGHT = 32
NUM_CLASSES = 38  # 33 русские буквы + 10 цифр + спецсимволы + blank

# Пути
DATASET_DIR = Path('../synthetic-dataset')
MODELS_DIR = Path('../backend/models/crnn')
MODELS_DIR.mkdir(parents=True, exist_ok=True)

# Ячейка 3: Датасет класс
class PassportDataset(Dataset):
    def __init__(self, images_dir, labels_file, img_height=32):
        self.images_dir = Path(images_dir)
        with open(labels_file, 'r', encoding='utf-8') as f:
            self.labels = json.load(f)
        self.img_height = img_height
        self.chars = "АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ0123456789-."
        self.char_to_idx = {char: idx for idx, char in enumerate(self.chars)}
        self.blank_idx = len(self.chars)
        
    def __len__(self):
        return len(self.labels)
    
    def __getitem__(self, idx):
        img_path = self.images_dir / self.labels[idx]['image']
        label = self.labels[idx]['text']
        
        # Загрузка и предобработка изображения
        image = cv2.imread(str(img_path), cv2.IMREAD_GRAYSCALE)
        h, w = image.shape
        scale = self.img_height / h
        new_w = int(w * scale)
        image = cv2.resize(image, (new_w, self.img_height))
        
        # Нормализация
        image = image.astype(np.float32) / 255.0
        image = (image - 0.5) / 0.5
        
        # Преобразование в тензор
        image_tensor = torch.from_numpy(image).unsqueeze(0)  # (1, H, W)
        
        # Преобразование метки в индексы
        label_indices = [self.char_to_idx.get(c, self.blank_idx) for c in label]
        label_tensor = torch.tensor(label_indices, dtype=torch.long)
        
        return image_tensor, label_tensor, label

# Ячейка 4: CTC Loss функция
def ctc_loss_fn(predictions, targets, input_lengths, target_lengths):
    """Вычисление CTC Loss."""
    log_probs = nn.functional.log_softmax(predictions, dim=2)
    loss = nn.CTCLoss(blank=37, reduction='mean', zero_infinity=True)(
        log_probs, targets, input_lengths, target_lengths
    )
    return loss

# Ячейка 5: Загрузка данных
# Разделите датасет на train/val
train_dataset = PassportDataset(
    DATASET_DIR / 'images',
    DATASET_DIR / 'train_labels.json',
    IMG_HEIGHT
)
val_dataset = PassportDataset(
    DATASET_DIR / 'images',
    DATASET_DIR / 'val_labels.json',
    IMG_HEIGHT
)

train_loader = DataLoader(train_dataset, batch_size=BATCH_SIZE, shuffle=True)
val_loader = DataLoader(val_dataset, batch_size=BATCH_SIZE, shuffle=False)

# Ячейка 6: Инициализация модели
model = CRNN(
    img_height=IMG_HEIGHT,
    num_channels=1,
    num_classes=NUM_CLASSES,
    hidden_size=256,
    num_lstm_layers=2
).to(DEVICE)

optimizer = optim.Adam(model.parameters(), lr=LEARNING_RATE)
scheduler = optim.lr_scheduler.ReduceLROnPlateau(optimizer, mode='min', factor=0.5, patience=5)

# Ячейка 7: Функция обучения
def train_epoch(model, loader, optimizer, device):
    model.train()
    total_loss = 0
    
    for images, labels, texts in tqdm(loader, desc='Training'):
        images = images.to(device)
        
        # Вычисление длин
        input_lengths = torch.full((images.size(0),), images.size(3), dtype=torch.long)
        target_lengths = torch.tensor([len(t) for t in texts], dtype=torch.long)
        labels = labels.to(device)
        
        # Forward pass
        outputs = model(images)
        log_probs = nn.functional.log_softmax(outputs, dim=2)
        
        # CTC Loss
        loss = nn.CTCLoss(blank=37, reduction='mean', zero_infinity=True)(
            log_probs.permute(1, 0, 2), labels, input_lengths, target_lengths
        )
        
        # Backward pass
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        
        total_loss += loss.item()
    
    return total_loss / len(loader)

# Ячейка 8: Функция валидации
def validate(model, loader, device):
    model.eval()
    total_loss = 0
    correct = 0
    total = 0
    
    with torch.no_grad():
        for images, labels, texts in tqdm(loader, desc='Validating'):
            images = images.to(device)
            input_lengths = torch.full((images.size(0),), images.size(3), dtype=torch.long)
            target_lengths = torch.tensor([len(t) for t in texts], dtype=torch.long)
            labels = labels.to(device)
            
            outputs = model(images)
            log_probs = nn.functional.log_softmax(outputs, dim=2)
            
            loss = nn.CTCLoss(blank=37, reduction='mean', zero_infinity=True)(
                log_probs.permute(1, 0, 2), labels, input_lengths, target_lengths
            )
            
            total_loss += loss.item()
            
            # Декодирование для проверки точности
            _, preds = outputs.max(2)
            # Простое декодирование (без полного CTC decode)
            # Для точной оценки используйте библиотеку ctcdecode
    
    return total_loss / len(loader), correct / total if total > 0 else 0

# Ячейка 9: Цикл обучения
best_val_loss = float('inf')
train_losses = []
val_losses = []

for epoch in range(EPOCHS):
    print(f'\nEpoch {epoch+1}/{EPOCHS}')
    
    train_loss = train_epoch(model, train_loader, optimizer, DEVICE)
    val_loss, val_acc = validate(model, val_loader, DEVICE)
    
    train_losses.append(train_loss)
    val_losses.append(val_loss)
    
    print(f'Train Loss: {train_loss:.4f}, Val Loss: {val_loss:.4f}, Val Acc: {val_acc:.4f}')
    
    scheduler.step(val_loss)
    
    # Сохранение лучшей модели
    if val_loss < best_val_loss:
        best_val_loss = val_loss
        torch.save({
            'epoch': epoch,
            'model_state_dict': model.state_dict(),
            'optimizer_state_dict': optimizer.state_dict(),
            'val_loss': val_loss,
        }, MODELS_DIR / 'crnn_russian_passport.pth')
        print(f'✅ Сохранена лучшая модель (Val Loss: {val_loss:.4f})')
    
    # Ранняя остановка
    if epoch > 10 and val_loss > best_val_loss * 1.5:
        print('Early stopping')
        break

# Ячейка 10: Графики
plt.figure(figsize=(12, 4))
plt.subplot(1, 2, 1)
plt.plot(train_losses, label='Train Loss')
plt.plot(val_losses, label='Val Loss')
plt.xlabel('Epoch')
plt.ylabel('Loss')
plt.legend()
plt.title('Training and Validation Loss')
plt.show()

print(f'\n✅ Обучение завершено! Лучшая модель сохранена в {MODELS_DIR / "crnn_russian_passport.pth"}')
```

### 2.2 Запуск обучения

```bash
# Активируйте виртуальное окружение
source venv/bin/activate

# Запустите Jupyter
jupyter notebook notebooks/01_train_crnn_russian.ipynb

# Или запустите напрямую
jupyter nbconvert --to notebook --execute notebooks/01_train_crnn_russian.ipynb
```

**Ожидаемое время**: 2-4 часа на GPU, 8-12 часов на CPU

**Целевая точность**: >96% на валидации

---

## 3. Обучение U-Net модели

### 3.1 Подготовка масок для сегментации

Создайте скрипт для генерации масок строк:

```python
# scripts/generate_line_masks.py
import cv2
import numpy as np
from pathlib import Path
import json

def create_line_mask(image_path, labels_path, output_path):
    """Создание маски строк текста."""
    image = cv2.imread(str(image_path))
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    
    # Загрузка координат строк из разметки
    with open(labels_path, 'r', encoding='utf-8') as f:
        labels = json.load(f)
    
    # Создание маски
    mask = np.zeros(gray.shape, dtype=np.uint8)
    
    for label in labels:
        # Предполагаем, что в разметке есть координаты bbox строк
        x, y, w, h = label['bbox']  # [x, y, width, height]
        mask[y:y+h, x:x+w] = 255
    
    cv2.imwrite(str(output_path), mask)
    return mask

# Применение ко всему датасету
dataset_dir = Path('synthetic-dataset')
for img_file in dataset_dir.glob('images/*.png'):
    label_file = dataset_dir / 'labels' / f'{img_file.stem}.json'
    mask_file = dataset_dir / 'masks' / f'{img_file.stem}_mask.png'
    mask_file.parent.mkdir(exist_ok=True)
    
    if label_file.exists():
        create_line_mask(img_file, label_file, mask_file)
```

### 3.2 Создание ноутбука для обучения U-Net

Создайте `notebooks/03_train_unet_lines.ipynb`:

```python
# Ячейка 1: Импорты
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import Dataset, DataLoader
from PIL import Image
import numpy as np
import cv2
from pathlib import Path
from tqdm import tqdm
import matplotlib.pyplot as plt

sys.path.append('../backend')
from services.unet_segmentation import UNet

# Ячейка 2: Настройки
DEVICE = 'cuda' if torch.cuda.is_available() else 'mps' if hasattr(torch.backends, 'mps') and torch.backends.mps.is_available() else 'cpu'
BATCH_SIZE = 8
EPOCHS = 30
LEARNING_RATE = 0.0001

DATASET_DIR = Path('../synthetic-dataset')
MODELS_DIR = Path('../backend/models/unet')
MODELS_DIR.mkdir(parents=True, exist_ok=True)

# Ячейка 3: Датасет
class SegmentationDataset(Dataset):
    def __init__(self, images_dir, masks_dir):
        self.images_dir = Path(images_dir)
        self.masks_dir = Path(masks_dir)
        self.image_files = list(self.images_dir.glob('*.png'))
    
    def __len__(self):
        return len(self.image_files)
    
    def __getitem__(self, idx):
        img_path = self.image_files[idx]
        mask_path = self.masks_dir / f'{img_path.stem}_mask.png'
        
        image = cv2.imread(str(img_path))
        image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        image = cv2.resize(image, (512, 512))
        image = image.astype(np.float32) / 255.0
        image = (image - 0.5) / 0.5
        image = torch.from_numpy(image).permute(2, 0, 1).float()
        
        mask = cv2.imread(str(mask_path), cv2.IMREAD_GRAYSCALE)
        mask = cv2.resize(mask, (512, 512))
        mask = (mask > 127).astype(np.float32)
        mask = torch.from_numpy(mask).unsqueeze(0).float()
        
        return image, mask

# Ячейка 4: Загрузка данных
train_dataset = SegmentationDataset(
    DATASET_DIR / 'images' / 'train',
    DATASET_DIR / 'masks' / 'train'
)
val_dataset = SegmentationDataset(
    DATASET_DIR / 'images' / 'val',
    DATASET_DIR / 'masks' / 'val'
)

train_loader = DataLoader(train_dataset, batch_size=BATCH_SIZE, shuffle=True)
val_loader = DataLoader(val_dataset, batch_size=BATCH_SIZE, shuffle=False)

# Ячейка 5: Модель и оптимизатор
model = UNet(in_channels=3, out_channels=1).to(DEVICE)
optimizer = optim.Adam(model.parameters(), lr=LEARNING_RATE)
criterion = nn.BCEWithLogitsLoss()

# Ячейка 6: Обучение
def train_epoch(model, loader, optimizer, criterion, device):
    model.train()
    total_loss = 0
    
    for images, masks in tqdm(loader, desc='Training'):
        images = images.to(device)
        masks = masks.to(device)
        
        outputs = model(images)
        loss = criterion(outputs, masks)
        
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        
        total_loss += loss.item()
    
    return total_loss / len(loader)

def validate(model, loader, criterion, device):
    model.eval()
    total_loss = 0
    
    with torch.no_grad():
        for images, masks in tqdm(loader, desc='Validating'):
            images = images.to(device)
            masks = masks.to(device)
            
            outputs = model(images)
            loss = criterion(outputs, masks)
            total_loss += loss.item()
    
    return total_loss / len(loader)

# Ячейка 7: Цикл обучения
best_val_loss = float('inf')

for epoch in range(EPOCHS):
    print(f'\nEpoch {epoch+1}/{EPOCHS}')
    
    train_loss = train_epoch(model, train_loader, optimizer, criterion, DEVICE)
    val_loss = validate(model, val_loader, criterion, DEVICE)
    
    print(f'Train Loss: {train_loss:.4f}, Val Loss: {val_loss:.4f}')
    
    if val_loss < best_val_loss:
        best_val_loss = val_loss
        torch.save({
            'epoch': epoch,
            'model_state_dict': model.state_dict(),
            'optimizer_state_dict': optimizer.state_dict(),
            'val_loss': val_loss,
        }, MODELS_DIR / 'unet_lines.pth')
        print(f'✅ Сохранена лучшая модель (Val Loss: {val_loss:.4f})')

print(f'\n✅ Обучение завершено! Модель сохранена в {MODELS_DIR / "unet_lines.pth"}')
```

---

## 4. Интеграция обученных моделей

### 4.1 Проверка наличия моделей

```bash
# Проверьте, что модели на месте
ls -lh backend/models/crnn/crnn_russian_passport.pth
ls -lh backend/models/unet/unet_lines.pth
```

### 4.2 Обновление docker-compose.yml

```yaml
environment:
  - ENABLE_UNET=true      # Включить сегментацию строк
  - ENABLE_CRNN=true      # Включить CRNN
  - ENABLE_PADDLE_OCR=false
  - ENABLE_GPU=true
```

---

## 5. Запуск системы

### 5.1 Пересборка и запуск

```bash
# Остановите текущие контейнеры
docker compose down

# Пересоберите backend с новыми моделями
docker compose build backend

# Запустите систему
docker compose up -d

# Проверьте логи
docker compose logs backend | grep -E "(CRNN|U-Net|✅)"
```

### 5.2 Локальный запуск (рекомендуется для Mac M1)

```bash
cd backend
source venv/bin/activate

# Установите переменные окружения
export ENABLE_UNET=true
export ENABLE_CRNN=true
export ENABLE_GPU=true
export API_PORT=8001

# Запустите сервер
python run.py
```

---

## 6. Проверка работы

### 6.1 Тест API

```bash
# Проверка health
curl http://localhost:8001/health

# Тест распознавания
curl -X POST http://localhost:8001/api/v1/ocr/process \
  -F "file=@test_passport.jpg" \
  | jq .
```

### 6.2 Проверка логов

```bash
# Проверьте, что модели загружены
docker compose logs backend | grep -E "(CRNN|U-Net)"

# Должны увидеть:
# ✅ CRNN модель загружена из ...
# ✅ U-Net модель для строк загружена из ...
# ✅ CRNN сервис инициализирован
# ✅ U-Net сервис инициализирован
```

### 6.3 Проверка точности

Сравните результаты до и после:

**До интеграции**:
- Точность ФИО: ~85%
- Точность дат: ~80%

**После интеграции**:
- Точность ФИО: ~95%+
- Точность дат: ~92%+

---

## 🎯 Быстрый старт (краткая версия)

```bash
# 1. Подготовка
cd passport-ocr-coursework/backend
python3.11 -m venv venv
source venv/bin/activate
pip install -r requirements.txt jupyter

# 2. Обучение CRNN
jupyter notebook ../notebooks/01_train_crnn_russian.ipynb
# Запустите все ячейки, дождитесь завершения

# 3. Обучение U-Net
jupyter notebook ../notebooks/03_train_unet_lines.ipynb
# Запустите все ячейки, дождитесь завершения

# 4. Запуск
export ENABLE_UNET=true ENABLE_CRNN=true ENABLE_GPU=true
python run.py

# 5. Тест
curl -X POST http://localhost:8001/api/v1/ocr/process \
  -F "file=@test_passport.jpg"
```

---

## ❓ Частые проблемы

### Модель не загружается
- Проверьте путь: `backend/models/crnn/crnn_russian_passport.pth`
- Проверьте формат: модель должна быть `.pth` файлом
- Проверьте права доступа: `chmod 644 backend/models/**/*.pth`

### Ошибка CUDA/MPS
- Для Mac M1: используйте `ENABLE_GPU=true` (автоматически определит MPS)
- Для NVIDIA: убедитесь, что CUDA установлена
- Для CPU: установите `ENABLE_GPU=false`

### Низкая точность
- Убедитесь, что модели обучены на достаточном количестве данных (5000+)
- Проверьте качество датасета
- Попробуйте дообучить модели на ваших данных

---

## 📚 Дополнительные ресурсы

- `CRNN_INTEGRATION.md` - Детали по CRNN
- `UNET_INTEGRATION.md` - Детали по U-Net
- `INTEGRATION_SUMMARY.md` - Общий обзор

**Удачи! 🚀**



