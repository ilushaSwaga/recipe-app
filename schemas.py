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
    
    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str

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

class RecipeCreate(RecipeBase):
    ingredients: List[str] = []

class RecipeUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    instructions: Optional[str] = None
    cooking_time: Optional[int] = None
    category: Optional[str] = None
    ingredients: Optional[List[str]] = None

class Recipe(RecipeBase):
    id: int
    owner_id: int
    owner: dict  # Изменили на dict - просто словарь с данными
    ingredients: List[str]
    
    class Config:
        from_attributes = True