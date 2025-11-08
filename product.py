"""
Product va PurchaseItem modellari
"""
from dataclasses import dataclass
from typing import Optional
from datetime import datetime


@dataclass
class Product:
    """Mahsulot"""
    
    id: Optional[int] = None
    name: str = ""
    category_id: Optional[int] = None
    category_name: Optional[str] = None
    firm_id: Optional[int] = None
    firm_name: Optional[str] = None
    price: float = 0.0
    previous_price: float = 0.0
    cheapest_price: float = 0.0
    photo_path: Optional[str] = None
    description: Optional[str] = None
    created_at: Optional[datetime] = None
    
    def to_dict(self) -> dict:
        """Dict ga o'girish"""
        return {
            'id': self.id,
            'name': self.name,
            'category_id': self.category_id,
            'category_name': self.category_name,
            'firm_id': self.firm_id,
            'firm_name': self.firm_name,
            'price': self.price,
            'previous_price': self.previous_price,
            'cheapest_price': self.cheapest_price,
            'photo_path': self.photo_path,
            'description': self.description
        }


@dataclass
class PurchaseItem:
    """Harid ro'yxatidagi mahsulot"""
    
    id: Optional[int] = None
    session_id: int = 0
    product_id: int = 0
    product_name: str = ""
    quantity: int = 0
    price: float = 0.0
    total_price: float = 0.0
    added_by_user_id: int = 0
    added_by_username: Optional[str] = None
    added_at: Optional[datetime] = None
    
    def calculate_total(self):
        """Jami narxni hisoblash"""
        self.total_price = self.price * self.quantity
    
    def to_dict(self) -> dict:
        """Dict ga o'girish"""
        return {
            'id': self.id,
            'session_id': self.session_id,
            'product_id': self.product_id,
            'product_name': self.product_name,
            'quantity': self.quantity,
            'price': self.price,
            'total_price': self.total_price,
            'added_by_user_id': self.added_by_user_id,
            'added_by_username': self.added_by_username
        }