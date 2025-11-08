"""
Validatsiya funksiyalari
"""
import re
from typing import Tuple


def validate_price(price_str: str) -> Tuple[bool, float, str]:
    """
    Narxni tekshirish
    Returns: (success, price_value, error_message)
    """
    try:
        price_str = price_str.strip().replace(',', '.')
        price = float(price_str)
        
        if price <= 0:
            return False, 0, "❌ Narx 0 dan katta bo'lishi kerak!"
        
        if price > 1000000:
            return False, 0, "❌ Narx juda katta (max: 1,000,000)"
        
        return True, price, ""
    except ValueError:
        return False, 0, "❌ Noto'g'ri format! Misol: 2.5 yoki 0.0025"


def validate_quantity(qty_str: str) -> Tuple[bool, int, str]:
    """
    Miqdorni tekshirish
    Returns: (success, quantity_value, error_message)
    """
    try:
        qty = int(qty_str.strip())
        
        if qty <= 0:
            return False, 0, "❌ Miqdor 0 dan katta bo'lishi kerak!"
        
        if qty > 100000:
            return False, 0, "❌ Miqdor juda katta (max: 100,000)"
        
        return True, qty, ""
    except ValueError:
        return False, 0, "❌ Faqat butun son kiriting!"


def validate_session_code(code: str) -> Tuple[bool, str, str]:
    """
    Session code ni tekshirish
    Returns: (success, code, error_message)
    """
    code = code.strip()
    
    if not code:
        return False, "", "❌ Kod bo'sh bo'lishi mumkin emas!"
    
    if not code.isdigit():
        return False, "", "❌ Faqat raqamlar kiriting!"
    
    if len(code) != 6:
        return False, "", "❌ Kod 6 ta raqamdan iborat bo'lishi kerak!"
    
    return True, code, ""


def validate_username(username: str) -> Tuple[bool, str, str]:
    """
    Username ni tekshirish
    Returns: (success, username, error_message)
    """
    username = username.strip().lstrip('@')
    
    if not username:
        return False, "", "❌ Username bo'sh bo'lishi mumkin emas!"
    
    if len(username) < 3:
        return False, "", "❌ Username kamida 3 ta belgi bo'lishi kerak!"
    
    if not re.match(r'^[a-zA-Z0-9_]+$', username):
        return False, "", "❌ Username faqat harflar, raqamlar va _ dan iborat bo'lishi mumkin!"
    
    return True, username, ""