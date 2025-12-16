"""
User repository for authentication operations.
"""
import logging
from datetime import datetime
from typing import Optional
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.user_models import UserDocument
from app.auth import hash_password

logger = logging.getLogger("qml_backend.user_repository")


class UserRepository:
    """Repository for user operations."""
    
    def __init__(self, db: AsyncIOMotorDatabase):
        self.collection = db["users"]
    
    async def create_user(self, user_id: str, username: str, email: str, password: str) -> UserDocument:
        """Create a new user."""
        hashed_pw = hash_password(password)
        
        user_doc = UserDocument(
            user_id=user_id,
            username=username,
            email=email,
            hashed_password=hashed_pw,
        )
        
        try:
            await self.collection.insert_one(user_doc.model_dump(by_alias=True))
            logger.info(f"Created user {user_id} (username: {username})")
        except Exception as e:
            if "duplicate" in str(e).lower():
                logger.warning(f"User {username} already exists")
                raise ValueError(f"Username or email already exists")
            raise
        
        return user_doc
    
    async def get_user_by_username(self, username: str) -> Optional[UserDocument]:
        """Retrieve user by username."""
        doc = await self.collection.find_one({"username": username})
        if doc:
            return UserDocument(**doc)
        return None
    
    async def get_user_by_email(self, email: str) -> Optional[UserDocument]:
        """Retrieve user by email."""
        doc = await self.collection.find_one({"email": email})
        if doc:
            return UserDocument(**doc)
        return None
    
    async def get_user_by_id(self, user_id: str) -> Optional[UserDocument]:
        """Retrieve user by ID."""
        doc = await self.collection.find_one({"_id": user_id})
        if doc:
            return UserDocument(**doc)
        return None
    
    async def user_exists(self, username: str, email: str) -> bool:
        """Check if username or email already exists."""
        doc = await self.collection.find_one({"$or": [{"username": username}, {"email": email}]})
        return doc is not None
