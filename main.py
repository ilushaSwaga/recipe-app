from fastapi import FastAPI, Depends, HTTPException, status, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from typing import List, Optional
import models, schemas, auth
from database import SessionLocal, engine, get_db
from jose import jwt
import os

# Инициализация базы данных при запуске
if os.environ.get("CREATE_ADMIN", "false").lower() == "true":
    from init_db import init_database
    init_database()

# Создаем таблицы
models.Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Recipe Management API",
    description="Сервис управления рецептами с поиском",
    version="1.0.0"
)

# Настройка статических файлов и шаблонов
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# Функции для работы с базой данных
def get_or_create_ingredient(db: Session, name: str) -> str:
    """Получаем или создаем ингредиент и возвращаем его название"""
    ingredient = db.query(models.Ingredient).filter(models.Ingredient.name == name).first()
    if not ingredient:
        ingredient = models.Ingredient(name=name)
        db.add(ingredient)
        db.commit()
        db.refresh(ingredient)
    return ingredient.name  # Возвращаем строку, а не объект

# HTML страницы
@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})

@app.get("/register", response_class=HTMLResponse)
async def register_page(request: Request):
    return templates.TemplateResponse("register.html", {"request": request})

@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard_page(request: Request):
    return templates.TemplateResponse("dashboard.html", {"request": request})

# НОВАЯ СТРАНИЦА: Админ-панель
@app.get("/admin", response_class=HTMLResponse)
async def admin_page(request: Request):
    return templates.TemplateResponse("admin.html", {"request": request})

# API эндпоинты
@app.post("/api/register", response_model=schemas.User)
def register(user: schemas.UserCreate, db: Session = Depends(get_db)):
    db_user = db.query(models.User).filter(
        (models.User.email == user.email) | (models.User.username == user.username)
    ).first()
    if db_user:
        raise HTTPException(status_code=400, detail="Email or username already registered")
    
    hashed_password = auth.get_password_hash(user.password)
    db_user = models.User(
        username=user.username,
        email=user.email,
        hashed_password=hashed_password,
        is_admin=False  # По умолчанию не админ
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

@app.post("/api/login")
def login(email: str = Form(...), password: str = Form(...), db: Session = Depends(get_db)):
    user = auth.authenticate_user(db, email, password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
        )
    
    # ИСПРАВЛЕНИЕ: добавляем is_admin в данные токена!
    access_token = auth.create_access_token(
        data={
            "sub": user.email,
            "is_admin": user.is_admin  # КЛЮЧЕВОЕ ИЗМЕНЕНИЕ!
        }
    )
    
    # И также возвращаем is_admin в ответе
    return {
        "access_token": access_token, 
        "token_type": "bearer", 
        "user_id": user.id, 
        "username": user.username,
        "is_admin": user.is_admin  # И здесь тоже!
    }

# Рецепты - CRUD операции
@app.post("/api/recipes/", response_model=schemas.Recipe, status_code=201)
def create_recipe(
    recipe: schemas.RecipeCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    # Создаем рецепт
    db_recipe = models.Recipe(
        title=recipe.title,
        description=recipe.description,
        instructions=recipe.instructions,
        cooking_time=recipe.cooking_time,
        category=recipe.category,
        is_public=recipe.is_public,  # Учитываем настройку публичности
        owner_id=current_user.id
    )
    db.add(db_recipe)
    db.commit()
    db.refresh(db_recipe)
    
    # Добавляем ингредиенты
    ingredient_names = []
    for ingredient_name in recipe.ingredients:
        name = get_or_create_ingredient(db, ingredient_name)
        ingredient_names.append(name)
        
        # Добавляем связь
        ingredient_obj = db.query(models.Ingredient).filter(
            models.Ingredient.name == name
        ).first()
        if ingredient_obj:
            db_recipe.ingredients.append(ingredient_obj)
    
    db.commit()
    
    # Возвращаем рецепт с именами ингредиентов
    return {
        "id": db_recipe.id,
        "title": db_recipe.title,
        "description": db_recipe.description,
        "instructions": db_recipe.instructions,
        "cooking_time": db_recipe.cooking_time,
        "category": db_recipe.category,
        "is_public": db_recipe.is_public,
        "owner_id": db_recipe.owner_id,
        "owner": {
            "id": current_user.id,
            "username": current_user.username,
            "email": current_user.email
        },
        "ingredients": ingredient_names
    }

@app.get("/api/recipes/", response_model=List[schemas.Recipe])
def read_recipes(
    skip: int = 0,
    limit: int = 100,
    category: Optional[str] = None,
    ingredient: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    """Только мои рецепты (для личного кабинета)"""
    query = db.query(models.Recipe).filter(models.Recipe.owner_id == current_user.id)
    
    if category:
        query = query.filter(models.Recipe.category == category)
    
    if ingredient:
        query = query.join(models.Recipe.ingredients).filter(
            models.Ingredient.name.ilike(f"%{ingredient}%")
        )
    
    recipes = query.offset(skip).limit(limit).all()
    
    # Преобразуем ингредиенты в строки
    result = []
    for recipe in recipes:
        ingredient_names = [ing.name for ing in recipe.ingredients]
        result.append({
            "id": recipe.id,
            "title": recipe.title,
            "description": recipe.description,
            "instructions": recipe.instructions,
            "cooking_time": recipe.cooking_time,
            "category": recipe.category,
            "is_public": recipe.is_public,
            "owner_id": recipe.owner_id,
            "owner": {
                "id": recipe.owner.id,
                "username": recipe.owner.username,
                "email": recipe.owner.email
            },
            "ingredients": ingredient_names
        })
    
    return result

@app.get("/api/recipes/{recipe_id}", response_model=schemas.Recipe)
def read_recipe(
    recipe_id: int, 
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    """Получить конкретный рецепт (только свой)"""
    recipe = db.query(models.Recipe).filter(
        models.Recipe.id == recipe_id,
        models.Recipe.owner_id == current_user.id
    ).first()
    if recipe is None:
        raise HTTPException(status_code=404, detail="Recipe not found")
    
    ingredient_names = [ing.name for ing in recipe.ingredients]
    
    return {
        "id": recipe.id,
        "title": recipe.title,
        "description": recipe.description,
        "instructions": recipe.instructions,
        "cooking_time": recipe.cooking_time,
        "category": recipe.category,
        "is_public": recipe.is_public,
        "owner_id": recipe.owner_id,
        "owner": {
            "id": recipe.owner.id,
            "username": recipe.owner.username,
            "email": recipe.owner.email
        },
        "ingredients": ingredient_names
    }

@app.put("/api/recipes/{recipe_id}", response_model=schemas.Recipe)
def update_recipe(
    recipe_id: int,
    recipe_update: schemas.RecipeUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    """Обновить рецепт (только свой)"""
    db_recipe = db.query(models.Recipe).filter(
        models.Recipe.id == recipe_id,
        models.Recipe.owner_id == current_user.id
    ).first()
    
    if db_recipe is None:
        raise HTTPException(status_code=404, detail="Recipe not found")
    
    # Обновляем поля
    update_data = recipe_update.dict(exclude_unset=True)
    
    if "ingredients" in update_data:
        # Очищаем старые ингредиенты
        db_recipe.ingredients.clear()
        # Добавляем новые
        ingredient_names = []
        for ingredient_name in update_data.pop("ingredients"):
            name = get_or_create_ingredient(db, ingredient_name)
            ingredient_names.append(name)
            
            ingredient_obj = db.query(models.Ingredient).filter(
                models.Ingredient.name == name
            ).first()
            if ingredient_obj:
                db_recipe.ingredients.append(ingredient_obj)
    
    for field, value in update_data.items():
        setattr(db_recipe, field, value)
    
    db.commit()
    
    ingredient_names = [ing.name for ing in db_recipe.ingredients]
    
    return {
        "id": db_recipe.id,
        "title": db_recipe.title,
        "description": db_recipe.description,
        "instructions": db_recipe.instructions,
        "cooking_time": db_recipe.cooking_time,
        "category": db_recipe.category,
        "is_public": db_recipe.is_public,
        "owner_id": db_recipe.owner_id,
        "owner": {
            "id": db_recipe.owner.id,
            "username": db_recipe.owner.username,
            "email": db_recipe.owner.email
        },
        "ingredients": ingredient_names
    }

@app.delete("/api/recipes/{recipe_id}")
def delete_recipe(
    recipe_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    """Удалить рецепт (только свой)"""
    db_recipe = db.query(models.Recipe).filter(
        models.Recipe.id == recipe_id,
        models.Recipe.owner_id == current_user.id
    ).first()
    
    if db_recipe is None:
        raise HTTPException(status_code=404, detail="Recipe not found")
    
    db.delete(db_recipe)
    db.commit()
    return {"message": "Recipe deleted successfully"}

# Публичные рецепты (ТОЛЬКО публичные рецепты)
@app.get("/api/public/recipes/", response_model=List[schemas.Recipe])
def get_all_public_recipes(
    category: Optional[str] = None,
    ingredient: Optional[str] = None,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """ТОЛЬКО публичные рецепты (для главной страницы)"""
    query = db.query(models.Recipe).filter(models.Recipe.is_public == True)
    
    if category:
        query = query.filter(models.Recipe.category == category)
    
    if ingredient:
        query = query.join(models.Recipe.ingredients).filter(
            models.Ingredient.name.ilike(f"%{ingredient}%")
        )
    
    recipes = query.limit(limit).all()
    
    # Преобразуем ингредиенты в строки
    result = []
    for recipe in recipes:
        ingredient_names = [ing.name for ing in recipe.ingredients]
        result.append({
            "id": recipe.id,
            "title": recipe.title,
            "description": recipe.description,
            "instructions": recipe.instructions,
            "cooking_time": recipe.cooking_time,
            "category": recipe.category,
            "is_public": recipe.is_public,
            "owner_id": recipe.owner_id,
            "owner": {
                "id": recipe.owner.id,
                "username": recipe.owner.username,
                "email": recipe.owner.email
            },
            "ingredients": ingredient_names
        })
    
    return result

# НОВЫЕ ЭНДПОИНТЫ: Админские функции

@app.get("/api/admin/users", response_model=List[schemas.User])
def get_all_users(
    db: Session = Depends(get_db),
    current_admin: models.User = Depends(auth.get_current_admin)
):
    """Получить всех пользователей (только для админа)"""
    users = db.query(models.User).all()
    return users

@app.delete("/api/admin/users/{user_id}")
def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_admin: models.User = Depends(auth.get_current_admin)
):
    """Удалить пользователя и все его рецепты (только для админа)"""
    # Нельзя удалить себя
    if user_id == current_admin.id:
        raise HTTPException(status_code=400, detail="Cannot delete yourself")
    
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Удаляем все рецепты пользователя
    db.query(models.Recipe).filter(models.Recipe.owner_id == user_id).delete()
    
    # Удаляем пользователя
    db.delete(user)
    db.commit()
    
    return {"message": f"User {user.username} and all their recipes deleted successfully"}

@app.delete("/api/admin/recipes/{recipe_id}")
def admin_delete_recipe(
    recipe_id: int,
    db: Session = Depends(get_db),
    current_admin: models.User = Depends(auth.get_current_admin)
):
    """Удалить любой рецепт (только для админа)"""
    recipe = db.query(models.Recipe).filter(models.Recipe.id == recipe_id).first()
    if not recipe:
        raise HTTPException(status_code=404, detail="Recipe not found")
    
    db.delete(recipe)
    db.commit()
    
    return {"message": f"Recipe '{recipe.title}' deleted by admin"}

@app.put("/api/admin/users/{user_id}/make-admin")
def make_user_admin(
    user_id: int,
    db: Session = Depends(get_db),
    current_admin: models.User = Depends(auth.get_current_admin)
):
    """Назначить пользователя админом (только для админа)"""
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    user.is_admin = True
    db.commit()
    
    return {"message": f"User {user.username} is now an admin"}

# Категории и ингредиенты
@app.get("/api/categories/")
def get_categories(db: Session = Depends(get_db)):
    categories = db.query(models.Recipe.category).distinct().all()
    return [cat[0] for cat in categories if cat[0]]

@app.get("/api/ingredients/", response_model=List[schemas.Ingredient])
def get_ingredients(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    ingredients = db.query(models.Ingredient).offset(skip).limit(limit).all()
    return ingredients

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)