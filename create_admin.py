"""
Скрипт для создания администратора
"""
import sys
sys.path.append('.')

from sqlalchemy.orm import Session
from database import SessionLocal, engine
import models
from auth import get_password_hash

def create_admin():
    """Создает администратора в базе данных"""
    print("🔄 Создание администратора...")
    
    # Создаем таблицы если их нет
    models.Base.metadata.create_all(bind=engine)
    
    db = SessionLocal()
    
    try:
        # Проверяем, есть ли уже админ
        admin = db.query(models.User).filter(
            models.User.email == "admin@example.com"
        ).first()
        
        if not admin:
            # Пароль для админа
            admin_password = "Admin123"
            
            # Создаем админа
            admin = models.User(
                username="admin",
                email="admin@example.com",
                hashed_password=get_password_hash(admin_password),
                is_admin=True
            )
            db.add(admin)
            db.commit()
            
            print("\n" + "="*50)
            print("✅ АДМИН СОЗДАН УСПЕШНО!")
            print("="*50)
            print("📋 Данные для входа:")
            print("   Email: admin@example.com")
            print("   Пароль: Admin123")
            print("="*50)
            print("⚠️  Смените пароль после первого входа!")
            print("="*50)
        else:
            print("ℹ️ Админ уже существует:")
            print(f"   Имя: {admin.username}")
            print(f"   Email: {admin.email}")
            print(f"   Админ: {'Да' if admin.is_admin else 'Нет'}")
            
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()

if __name__ == "__main__":
    create_admin()
