"""
Purchase Session modeli
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Dict, Optional
from enum import Enum


class SessionStatus(Enum):
    """Session holatlari"""
    ACTIVE = "active"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


@dataclass
class PurchaseSession:
    """Harid sessiyasi"""
    
    id: Optional[int] = None
    session_code: str = ""
    creator_user_id: int = 0
    participants: List[int] = field(default_factory=list)
    firm_locks: Dict[int, int] = field(default_factory=dict)  # {firm_id: user_id}
    status: SessionStatus = SessionStatus.ACTIVE
    created_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    
    def add_participant(self, user_id: int) -> bool:
        """Ishtirokchi qo'shish"""
        if user_id not in self.participants:
            self.participants.append(user_id)
            return True
        return False
    
    def remove_participant(self, user_id: int) -> bool:
        """Ishtirokchini o'chirish"""
        if user_id in self.participants:
            self.participants.remove(user_id)
            return True
        return False
    
    def is_participant(self, user_id: int) -> bool:
        """User ishtirokchimi?"""
        return user_id in self.participants
    
    def lock_firm(self, firm_id: int, user_id: int) -> bool:
        """Firmani band qilish"""
        if firm_id not in self.firm_locks:
            self.firm_locks[firm_id] = user_id
            return True
        return False
    
    def unlock_firm(self, firm_id: int) -> bool:
        """Firma lock ini ochish"""
        if firm_id in self.firm_locks:
            del self.firm_locks[firm_id]
            return True
        return False
    
    def is_firm_locked(self, firm_id: int) -> bool:
        """Firma band qilinganmi?"""
        return firm_id in self.firm_locks
    
    def get_firm_locker(self, firm_id: int) -> Optional[int]:
        """Firmani kim band qilgan?"""
        return self.firm_locks.get(firm_id)
    
    def is_active(self) -> bool:
        """Session faolmi?"""
        return self.status == SessionStatus.ACTIVE
    
    def to_dict(self) -> dict:
        """Dict ga o'girish"""
        return {
            'id': self.id,
            'session_code': self.session_code,
            'creator_user_id': self.creator_user_id,
            'participants': self.participants,
            'firm_locks': self.firm_locks,
            'status': self.status.value,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None
        }