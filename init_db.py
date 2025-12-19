"""
Инициализация базы данных
"""
import os
import sys
sys.path.append('.')

def init_database():
    print("🔄 Инициализация базы данных...")
    
    from database import engine, Base
    import models
    
    # Создаем все таблицы
    Base.metadata.create_all(bind=engine)
    print("✅ Таблицы созданы")
    
    # Создаем админа если установлена переменная окружения
    if os.environ.get("CREATE_ADMIN", "false").lower() == "true":
        from sqlalchemy.orm import Session
        from database import SessionLocal
        from auth import get_password_hash
        
        db = SessionLocal()
        try:
            admin = db.query(models.User).filter(
                models.User.email == "admin@example.com"
            ).first()
            
            if not admin:
                admin_password = os.environ.get("ADMIN_PASSWORD", "Admin123")
                admin = models.User(
                    username="admin",
                    email="admin@example.com",
                    hashed_password=get_password_hash(admin_password),
                    is_admin=True
                )
                db.add(admin)
                db.commit()
                print(f"✅ Админ создан: admin@example.com / {admin_password}")
        except Exception as e:
            print(f"⚠️ Ошибка создания админа: {e}")
        finally:
            db.close()
    
    print("🎯 База данных готова")

if __name__ == "__main__":
    init_database()
