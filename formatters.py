"""
Formatlash funksiyalari
"""
import re
from datetime import datetime
from typing import Optional


def format_price(price) -> str:
    """
    Narxni formatlash (USD)
    Misol: 2.5 -> "2.5", 0.0025 -> "0.0025"
    """
    try:
        if isinstance(price, str):
            price = price.replace(',', '.')
        
        price_float = float(price)
        
        if price_float == 0:
            return "0"
        
        # 4 ta kasrli raqam bilan
        formatted = f"{price_float:.4f}"
        
        # Ortiqcha nollarni olib tashlash
        formatted = formatted.rstrip('0').rstrip('.')
        
        return formatted
    except:
        return "0"


def format_price_display(price) -> str:
    """Narxni $ belgisi bilan"""
    return f"${format_price(price)}"


def format_date(dt: Optional[datetime]) -> str:
    """
    Sanani formatlash
    Misol: 2024-11-06
    """
    if not dt:
        return "N/A"
    
    if isinstance(dt, str):
        try:
            dt = datetime.fromisoformat(dt.replace('Z', '+00:00'))
        except:
            return dt[:10] if len(dt) >= 10 else dt
    
    return dt.strftime("%Y-%m-%d")


def format_datetime(dt: Optional[datetime]) -> str:
    """
    Sana va vaqtni formatlash
    Misol: 2024-11-06 15:30
    """
    if not dt:
        return "N/A"
    
    if isinstance(dt, str):
        try:
            dt = datetime.fromisoformat(dt.replace('Z', '+00:00'))
        except:
            return dt[:16] if len(dt) >= 16 else dt
    
    return dt.strftime("%Y-%m-%d %H:%M")


def clean_phone(phone: str) -> str:
    """
    Telefon raqamni tozalash
    Misol: "+998 90 123 45 67" -> "998901234567"
    """
    return re.sub(r'[^0-9]', '', phone)


def format_number(num: int) -> str:
    """
    Raqamni vergul bilan formatlash
    Misol: 1000000 -> "1,000,000"
    """
    return f"{num:,}"


def truncate_text(text: str, length: int = 50) -> str:
    """
    Matnni qisqartirish
    Misol: "Juda uzun matn..." -> "Juda uzun..."
    """
    if len(text) <= length:
        return text
    return text[:length-3] + "..."