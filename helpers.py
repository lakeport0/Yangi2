"""
Umumiy yordamchi funksiyalar
"""
import random
import string
import re
import os
from typing import Optional, Dict


def generate_session_code(length: int = 6) -> str:
    """
    Tasodifiy session code yaratish
    Misol: "837492"
    """
    return ''.join(random.choices(string.digits, k=length))


def get_user_display_name(user_data: Dict) -> str:
    """
    User nomini olish
    Priority: username > first_name+last_name > user_id
    """
    username = user_data.get('username')
    if username:
        return f"@{username}"
    
    first_name = user_data.get('first_name', '')
    last_name = user_data.get('last_name', '')
    
    if first_name:
        full_name = first_name
        if last_name:
            full_name += f" {last_name}"
        return full_name
    
    user_id = user_data.get('user_id')
    return f"User_{user_id}"


def clean_photo_path(photo_path: str) -> str:
    """
    Rasm yo'lini tozalash
    """
    if not photo_path:
        return ""
    
    cleaned = photo_path.strip()
    cleaned = cleaned.replace('\\', '/')
    cleaned = re.sub(r'\s+', ' ', cleaned)
    
    dir_name = os.path.dirname(cleaned)
    file_name = os.path.basename(cleaned)
    file_name = re.sub(r'\s+', ' ', file_name).strip()
    
    cleaned = os.path.join(dir_name, file_name).replace('\\', '/')
    
    return cleaned


def is_valid_file_size(file_size: int, max_mb: int = 10) -> bool:
    """
    Fayl hajmini tekshirish
    """
    max_bytes = max_mb * 1024 * 1024
    return file_size <= max_bytes


def parse_firm_locks(locks_json: str) -> Dict[int, int]:
    """
    JSON dan firm locks ni parse qilish
    """
    import json
    try:
        if not locks_json:
            return {}
        locks = json.loads(locks_json)
        return {int(k): int(v) for k, v in locks.items()}
    except:
        return {}


def serialize_firm_locks(locks: Dict[int, int]) -> str:
    """
    Firm locks ni JSON ga o'girish
    """
    import json
    try:
        return json.dumps(locks)
    except:
        return "{}"


def parse_participants(participants_json: str) -> list:
    """
    JSON dan participants ni parse qilish
    """
    import json
    try:
        if not participants_json:
            return []
        return json.loads(participants_json)
    except:
        return []


def serialize_participants(participants: list) -> str:
    """
    Participants ni JSON ga o'girish
    """
    import json
    try:
        return json.dumps(participants)
    except:
        return "[]"