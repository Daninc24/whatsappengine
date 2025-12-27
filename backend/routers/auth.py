from fastapi import APIRouter, HTTPException, status, Depends
from motor.motor_asyncio import AsyncIOMotorDatabase
from datetime import timedelta
import secrets
import string

from database import get_database
from models import UserCreate, UserLogin, Token, User, OTPVerify
from auth import authenticate_user, create_access_token, get_password_hash, get_current_user
from config import settings

router = APIRouter()

def generate_otp() -> str:
    """Generate 6-digit OTP"""
    return ''.join(secrets.choice(string.digits) for _ in range(6))

@router.post("/register", response_model=dict)
async def register(
    user_data: UserCreate,
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    # Check if user already exists
    existing_user = await db.users.find_one({"phone_number": user_data.phone_number})
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Phone number already registered"
        )
    
    # Check email if provided
    if user_data.email:
        existing_email = await db.users.find_one({"email": user_data.email})
        if existing_email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered"
            )
    
    # Generate OTP
    otp = generate_otp()
    
    # Create user document
    user_doc = {
        "phone_number": user_data.phone_number,
        "password_hash": get_password_hash(user_data.password),
        "full_name": user_data.full_name,
        "role": "merchant",
        "is_verified": False,
        "is_active": True,
        "otp": otp,
        "otp_expires_at": None,  # Set expiry time in production
        "created_at": None,
        "updated_at": None
    }
    
    # Only add email if provided and not empty
    if user_data.email and user_data.email.strip():
        user_doc["email"] = user_data.email.strip()
    
    result = await db.users.insert_one(user_doc)
    
    # In production, send OTP via SMS
    # For now, return it in response (development only)
    return {
        "message": "User registered successfully. Please verify with OTP.",
        "user_id": str(result.inserted_id),
        "otp": otp  # Remove this in production
    }

@router.post("/verify-otp")
async def verify_otp(
    otp_data: OTPVerify,
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    user = await db.users.find_one({"phone_number": otp_data.phone_number})
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    if user.get("otp") != otp_data.otp:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid OTP"
        )
    
    # Mark user as verified
    await db.users.update_one(
        {"phone_number": otp_data.phone_number},
        {
            "$set": {"is_verified": True},
            "$unset": {"otp": "", "otp_expires_at": ""}
        }
    )
    
    return {"message": "Phone number verified successfully"}

@router.post("/login", response_model=Token)
async def login(
    user_credentials: UserLogin,
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    user = await authenticate_user(db, user_credentials.phone_number, user_credentials.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect phone number or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    if not user.get("is_verified", False):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Phone number not verified"
        )
    
    access_token_expires = timedelta(minutes=settings.access_token_expire_minutes)
    access_token = create_access_token(
        data={"sub": user["phone_number"]}, expires_delta=access_token_expires
    )
    
    return {"access_token": access_token, "token_type": "bearer"}

@router.get("/me", response_model=dict)
async def get_current_user_info(
    db: AsyncIOMotorDatabase = Depends(get_database),
    current_user: dict = Depends(get_current_user)
):
    # Remove sensitive information
    user_info = {
        "id": str(current_user["_id"]),
        "phone_number": current_user["phone_number"],
        "full_name": current_user["full_name"],
        "email": current_user.get("email"),
        "role": current_user["role"],
        "is_verified": current_user["is_verified"],
        "created_at": current_user.get("created_at")
    }
    
    return user_info