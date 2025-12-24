"""
Скрипт для запуска FastAPI приложения.

Использование:
    python -m uvicorn run:app --reload
    или
    python run.py
"""

import os
import uvicorn

if __name__ == "__main__":
    # Проверка доступности MPS для Mac M1/M2
    try:
        import torch
        if torch.backends.mps.is_available():
            print("✅ MPS (Apple Silicon GPU) доступен")
            os.environ.setdefault("ENABLE_GPU", "true")
        elif torch.cuda.is_available():
            print("✅ CUDA (NVIDIA GPU) доступен")
            os.environ.setdefault("ENABLE_GPU", "true")
        else:
            print("⚠️  GPU не доступен, используется CPU")
    except Exception as e:
        print(f"⚠️  Не удалось проверить GPU: {e}")
    
    port = int(os.getenv("API_PORT", "8001"))
    host = os.getenv("API_HOST", "0.0.0.0")
    
    uvicorn.run(
        "main:app",
        host=host,
        port=port,
        reload=True,
        log_level="info",
    )

