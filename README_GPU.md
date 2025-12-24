# Запуск с поддержкой GPU

## Требования

- NVIDIA GPU с поддержкой CUDA
- NVIDIA Container Toolkit установлен
- Docker с поддержкой GPU

## Установка NVIDIA Container Toolkit

### Ubuntu/Debian
```bash
distribution=$(. /etc/os-release;echo $ID$VERSION_ID)
curl -s -L https://nvidia.github.io/nvidia-docker/gpgkey | sudo apt-key add -
curl -s -L https://nvidia.github.io/nvidia-docker/$distribution/nvidia-docker.list | sudo tee /etc/apt/sources.list.d/nvidia-docker.list

sudo apt-get update && sudo apt-get install -y nvidia-container-toolkit
sudo systemctl restart docker
```

### Проверка
```bash
docker run --rm --gpus all nvidia/cuda:11.8.0-base-ubuntu22.04 nvidia-smi
```

## Запуск с GPU

```bash
# Используйте специальный docker-compose файл для GPU
docker compose -f docker-compose.gpu.yml up -d --build
```

## Переменные окружения

В `docker-compose.gpu.yml` уже настроено:
- `ENABLE_GPU=true` - включить использование GPU
- `ENABLE_PADDLE_OCR=true` - использовать PaddleOCR (тоже с GPU)

Для отключения PaddleOCR (только EasyOCR):
```yaml
environment:
  - ENABLE_PADDLE_OCR=false
```

## Проверка работы GPU

```bash
# Логи backend должны показывать использование GPU
docker compose -f docker-compose.gpu.yml logs backend | grep -i gpu

# Или проверьте через nvidia-smi внутри контейнера
docker compose -f docker-compose.gpu.yml exec backend nvidia-smi
```

## Производительность

С GPU обработка должна быть в 5-10 раз быстрее, особенно для PaddleOCR.



