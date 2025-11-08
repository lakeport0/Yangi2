"""
User modeli
"""
from dataclasses import dataclass
from typing import Optional
from enum import Enum
from datetime import datetime


class UserRole(Enum):
    """User rollari"""
    ADMIN = "admin"
    USER = "user"
    GUEST = "guest"


@dataclass
class User:
    """Foydalanuvchi"""
    
    user_id: int = 0
    username: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    role: UserRole = UserRole.USER
    is_active: bool = True
    created_at: Optional[datetime] = None
    last_active: Optional[datetime] = None
    
    def get_display_name(self) -> str:
        """Ko'rsatiladigan ism"""
        if self.username:
            return f"@{self.username}"
        elif self.first_name:
            name = self.first_name
            if self.last_name:
                name += f" {self.last_name}"
            return name
        else:
            return f"User_{self.user_id}"
    
    def is_admin(self) -> bool:
        """Admin mi?"""
        return self.role == UserRole.ADMIN
    
    def to_dict(self) -> dict:
        """Dict ga o'girish"""
        return {
            'user_id': self.user_id,
            'username': self.username,
            'first_name': self.first_name,
            'last_name': self.last_name,
            'role': self.role.value,
            'is_active': self.is_active
        }