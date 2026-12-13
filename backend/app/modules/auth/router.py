from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from bson import ObjectId
from jose import JWTError, jwt
from pymongo.errors import DuplicateKeyError
from pydantic import BaseModel, EmailStr, Field

from app.core.database import database
from app.core.security import create_access_token, hash_password, verify_password
from app.core.config import get_settings

router = APIRouter(prefix="/auth", tags=["Authentication"])
bearer = HTTPBearer(auto_error=False)


class RegisterRequest(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    id: str
    name: str
    email: EmailStr
    role: str
    created_at: datetime


async def require_admin(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> UserResponse:
    user = await current_user(credentials)
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Administrator access required")
    return user


@router.get("/me", response_model=UserResponse)
async def current_user(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> UserResponse:
    error = HTTPException(status_code=401, detail="Invalid or expired token", headers={"WWW-Authenticate": "Bearer"})
    if credentials is None:
        raise error
    settings = get_settings()
    try:
        payload = jwt.decode(credentials.credentials, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm], options={"require_exp": True, "require_sub": True})
        subject = payload.get("sub")
        if not isinstance(subject, str) or not ObjectId.is_valid(subject):
            raise error
    except JWTError:
        raise error
    user = await database.users.find_one({"_id": ObjectId(subject)})
    if user is None:
        raise error
    return UserResponse(id=str(user["_id"]), name=user["name"], email=user["email"], role=user["role"], created_at=user["created_at"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(payload: RegisterRequest) -> TokenResponse:
    existing_user = await database.users.find_one({"email": payload.email.lower()})
    if existing_user:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An account with this email already exists")
    user = {"name": payload.name, "email": payload.email.lower(), "password_hash": hash_password(payload.password), "role": "customer", "created_at": datetime.now(timezone.utc)}
    try:
        result = await database.users.insert_one(user)
    except DuplicateKeyError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An account with this email already exists")
    return TokenResponse(access_token=create_access_token(str(result.inserted_id)))


@router.post("/login", response_model=TokenResponse)
async def login(payload: LoginRequest) -> TokenResponse:
    user = await database.users.find_one({"email": payload.email.lower()})
    if not user or not verify_password(payload.password, user["password_hash"]):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect email or password")
    return TokenResponse(access_token=create_access_token(str(user["_id"])))
