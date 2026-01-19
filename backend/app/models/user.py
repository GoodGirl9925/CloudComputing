"""
User models
"""
from pydantic import BaseModel, Field, EmailStr, ConfigDict, BeforeValidator
from typing import Optional, Annotated, Any
from datetime import datetime
from bson import ObjectId

# Fix PyObjectId for Pydantic v2
# 使用 Pydantic v2 的 Annotated 方式处理 ObjectId
PyObjectId = Annotated[str, BeforeValidator(str)]

class UserBase(BaseModel):
    """Base user model"""
    email: EmailStr
    username: str = Field(..., min_length=3, max_length=50)


class UserCreate(UserBase):
    """User creation model"""
    password: str = Field(..., min_length=6)


class UserLogin(BaseModel):
    """User login model"""
    email: EmailStr
    password: str


class User(UserBase):
    """Full user model"""
    id: Optional[str] = Field(default=None, alias="_id")
    hashed_password: str
    is_active: bool = True
    is_admin: bool = False
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    # Learning statistics
    total_questions_answered: int = 0
    correct_answers: int = 0
    total_study_time: int = 0  # in minutes

    # Settings
    preferred_difficulty: str = "medium"  # easy, medium, hard
    preferred_question_count: int = 10

    # Pydantic v2 配置写法
    model_config = ConfigDict(populate_by_name=True)


class UserResponse(BaseModel):
    """User response model (without sensitive data)"""
    id: str
    email: EmailStr
    username: str
    is_active: bool
    created_at: datetime
    total_questions_answered: int
    correct_answers: int
    preferred_difficulty: str


class Token(BaseModel):
    """JWT Token model"""
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class TokenData(BaseModel):
    """Token data extracted from JWT"""
    user_id: Optional[str] = None
    email: Optional[str] = None


class UserStats(BaseModel):
    """User statistics model"""
    total_questions: int
    correct_answers: int
    accuracy_rate: float
    weak_points: list[str]
    strong_points: list[str]
    study_streak: int
    last_study_date: Optional[datetime]