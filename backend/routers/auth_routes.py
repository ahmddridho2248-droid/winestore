from fastapi import APIRouter, Depends
from pydantic import BaseModel

from auth import authenticate_user, get_current_user, register_user
from database import get_user_interacted_wine_ids

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


class RegisterRequest(BaseModel):
    name: str
    email: str
    password: str


class LoginRequest(BaseModel):
    email: str
    password: str


@router.post("/register")
def register(payload: RegisterRequest):
    result = register_user(payload.name, payload.email, payload.password)
    result["taste_profile"] = get_user_interacted_wine_ids(result["user"]["id"])
    return result


@router.post("/login")
def login(payload: LoginRequest):
    result = authenticate_user(payload.email, payload.password)
    result["taste_profile"] = get_user_interacted_wine_ids(result["user"]["id"])
    return result


@router.get("/me")
def me(current_user: dict = Depends(get_current_user)):
    taste_profile = get_user_interacted_wine_ids(current_user["id"])
    return {
        "user": current_user,
        "taste_profile": taste_profile,
    }
