#!/usr/bin/env python3
"""
Точка входа для запуска сервера (используется на Render)
"""
import os
import uvicorn

if __name__ == "__main__":
    # Получаем порт из переменных окружения (Render предоставляет PORT)
    port = int(os.environ.get("PORT", 8000))
    
    print("="*50)
    print("🚀 Запуск Recipe Management System")
    print("="*50)
    print(f"🌐 Порт: {port}")
    print(f"🔧 Режим: {'Разработка' if os.environ.get('DEBUG') else 'Продакшен'}")
    print("="*50)
    
    # Запускаем сервер
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=port,
        reload=False,  # На продакшене отключаем авто-перезагрузку
        log_level="info"
    )
