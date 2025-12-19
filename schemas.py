from pydantic import BaseModel
from typing import List, Optional

class UserBase(BaseModel):
    username: str
    email: str

class UserCreate(UserBase):
    password: str

class UserLogin(BaseModel):
    email: str
    password: str

class User(UserBase):
    id: int
    is_admin: bool = False  # НОВОЕ
    
    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str
    user_id: int
    username: str
    is_admin: bool  # НОВОЕ: возвращаем в токене

class IngredientBase(BaseModel):
    name: str

class IngredientCreate(IngredientBase):
    pass

class Ingredient(IngredientBase):
    id: int
    
    class Config:
        from_attributes = True

class RecipeBase(BaseModel):
    title: str
    description: str
    instructions: str
    cooking_time: int
    category: str
    is_public: bool = True  # НОВОЕ

class RecipeCreate(RecipeBase):
    ingredients: List[str] = []

class RecipeUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    instructions: Optional[str] = None
    cooking_time: Optional[int] = None
    category: Optional[str] = None
    is_public: Optional[bool] = None  # НОВОЕ
    ingredients: Optional[List[str]] = None

class Recipe(RecipeBase):
    id: int
    owner_id: int
    owner: dict
    ingredients: List[str]
    
    class Config:
        from_attributes = True