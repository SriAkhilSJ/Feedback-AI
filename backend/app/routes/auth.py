from fastapi import APIRouter, HTTPException, Depends
from typing import Dict, Any
from app.schemas.auth import UserRegister, UserLogin, UserProfile
from app.database import get_db, is_supabase_connected

router = APIRouter(prefix="/auth", tags=["Authentication"])

@router.post("/register")
async def register(user_data: UserRegister):
    """Register a new user account with Supabase Auth"""
    db = get_db()
    if is_supabase_connected() and db:
        try:
            res = db.auth.sign_up({
                "email": user_data.email,
                "password": user_data.password,
                "options": {
                    "data": {
                        "full_name": user_data.full_name,
                        "company_name": user_data.company_name
                    }
                }
            })
            return {"status": "success", "user": res.user, "session": res.session}
        except Exception as e:
            raise HTTPException(status_code=400, detail=str(e))
    # Local fallback for instant onboarding
    return {
        "status": "success",
        "message": "User registered (offline dev mode)",
        "user": {
            "id": "mock-user-123",
            "email": user_data.email,
            "full_name": user_data.full_name
        }
    }

@router.post("/login")
async def login(credentials: UserLogin):
    """Authenticate existing user"""
    db = get_db()
    if is_supabase_connected() and db:
        try:
            res = db.auth.sign_in_with_password({
                "email": credentials.email,
                "password": credentials.password
            })
            return {"status": "success", "user": res.user, "session": res.session}
        except Exception as e:
            raise HTTPException(status_code=401, detail="Invalid credentials or authentication error")
    return {
        "status": "success",
        "message": "Login successful (dev mode)",
        "user": {
            "id": "mock-user-123",
            "email": credentials.email,
            "full_name": "Demo Analyst"
        },
        "token": "dev-jwt-token-sample"
    }

@router.get("/me")
async def get_current_user():
    """Retrieve logged in user profile"""
    return {
        "id": "mock-user-123",
        "email": "analyst@lunetron.com",
        "full_name": "Lunetron Analyst",
        "role": "owner"
    }
