"""
Authentication routes
"""
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import JWTError, jwt
from passlib.context import CryptContext
from datetime import datetime, timedelta
from typing import Optional
from motor.motor_asyncio import AsyncIOMotorClient
from bson import ObjectId

from ..config import settings
from ..models.user import UserCreate, UserLogin, UserResponse, Token, TokenData

router = APIRouter(prefix="/auth", tags=["authentication"])

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# OAuth2 scheme
oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{settings.API_V1_PREFIX}/auth/login")

# Database connection (will be set in main.py)
db = None


def set_database(database):
    """Set the database instance"""
    global db
    db = database


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify password against hash"""
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """Hash password"""
    return pwd_context.hash(password)


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Create JWT access token"""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return encoded_jwt


async def get_current_user(token: str = Depends(oauth2_scheme)) -> dict:
    """Get current user from JWT token"""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
        user_id: str = payload.get("sub")
        if user_id is None:
            raise credentials_exception
        token_data = TokenData(user_id=user_id)
    except JWTError:
        raise credentials_exception

    user = await db.users.find_one({"_id": ObjectId(token_data.user_id)})
    if user is None:
        raise credentials_exception
    return user


async def get_current_active_user(current_user: dict = Depends(get_current_user)) -> dict:
    """Get current active user"""
    if not current_user.get("is_active", True):
        raise HTTPException(status_code=400, detail="Inactive user")
    return current_user


@router.post("/register", response_model=UserResponse)
async def register(user: UserCreate):
    """Register a new user"""
    if db is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database connection is not available"
        )

    # Check if user exists
    existing_username = await db.users.find_one({"email": user.email})
    if existing_username:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already taken"
        )

    # Create user
    user_doc = {
        "email": user.email,
        "username": user.username,
        "hashed_password": get_password_hash(user.password),
        "is_active": True,
        "is_admin": False,
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow(),
        "total_questions_answered": 0,
        "correct_answers": 0,
        "total_study_time": 0,
        "preferred_difficulty": "medium",
        "preferred_question_count": 10
    }

    result = await db.users.insert_one(user_doc)

    return UserResponse(
        id=str(result.inserted_id),
        email=user.email,
        username=user.username,
        is_active=True,
        created_at=user_doc["created_at"],
        total_questions_answered=0,
        correct_answers=0,
        preferred_difficulty="medium"
    )


@router.post("/login", response_model=Token)
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    """Login and get access token"""
    user = await db.users.find_one({"email": form_data.username})
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not verify_password(form_data.password, user["hashed_password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token_expires = timedelta(minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": str(user["_id"])},
        expires_delta=access_token_expires
    )

    return Token(
        access_token=access_token,
        token_type="bearer",
        expires_in=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60
    )


@router.get("/me", response_model=UserResponse)
async def get_me(current_user: dict = Depends(get_current_active_user)):
    """Get current user info"""
    return UserResponse(
        id=str(current_user["_id"]),
        email=current_user["email"],
        username=current_user["username"],
        is_active=current_user.get("is_active", True),
        created_at=current_user.get("created_at", datetime.utcnow()),
        total_questions_answered=current_user.get("total_questions_answered", 0),
        correct_answers=current_user.get("correct_answers", 0),
        preferred_difficulty=current_user.get("preferred_difficulty", "medium")
    )


@router.put("/me", response_model=UserResponse)
async def update_me(
        preferred_difficulty: str = None,
        preferred_question_count: int = None,
        current_user: dict = Depends(get_current_active_user)
):
    """Update current user settings"""
    update_data = {"updated_at": datetime.utcnow()}

    if preferred_difficulty and preferred_difficulty in ["easy", "medium", "hard"]:
        update_data["preferred_difficulty"] = preferred_difficulty

    if preferred_question_count and 1 <= preferred_question_count <= 50:
        update_data["preferred_question_count"] = preferred_question_count

    await db.users.update_one(
        {"_id": current_user["_id"]},
        {"$set": update_data}
    )

    updated_user = await db.users.find_one({"_id": current_user["_id"]})

    return UserResponse(
        id=str(updated_user["_id"]),
        email=updated_user["email"],
        username=updated_user["username"],
        is_active=updated_user.get("is_active", True),
        created_at=updated_user.get("created_at", datetime.utcnow()),
        total_questions_answered=updated_user.get("total_questions_answered", 0),
        correct_answers=updated_user.get("correct_answers", 0),
        preferred_difficulty=updated_user.get("preferred_difficulty", "medium")
    )


@router.get("/stats")
async def get_stats(current_user: dict = Depends(get_current_active_user)):
    """Get user learning statistics"""
    total = current_user.get("total_questions_answered", 0)
    correct = current_user.get("correct_answers", 0)

    # Get error book stats
    error_count = await db.error_records.count_documents({"user_id": str(current_user["_id"])})
    mastered_count = await db.error_records.count_documents({
        "user_id": str(current_user["_id"]),
        "mastered": True
    })

    return {
        "total_questions_answered": total,
        "correct_answers": correct,
        "accuracy_rate": correct / total if total > 0 else 0,
        "total_errors": error_count,
        "mastered_errors": mastered_count,
        "study_time_minutes": current_user.get("total_study_time", 0)
    }
