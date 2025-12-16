"""
User-related Pydantic models for authentication.
"""
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class UserRegisterRequest(BaseModel):
    """Request body for user registration."""
    username: str = Field(..., min_length=3, max_length=50)
    email: str = Field(..., min_length=5)
    password: str = Field(..., min_length=6)


class UserLoginRequest(BaseModel):
    """Request body for user login."""
    username: str
    password: str


class UserResponse(BaseModel):
    """User response (without password)."""
    user_id: str = Field(..., alias="_id")
    username: str
    email: str
    created_at: datetime
    
    class Config:
        populate_by_name = True


class TokenResponse(BaseModel):
    """JWT token response."""
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class UserDocument(BaseModel):
    """MongoDB document for users."""
    user_id: str = Field(..., alias="_id")
    username: str
    email: str
    hashed_password: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        populate_by_name = True
