"""
Asosiy menyu klaviaturalari
"""
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton


def get_main_menu(is_admin: bool = False) -> ReplyKeyboardMarkup:
    """
    Asosiy menyu
    """
    keyboard = [
        [KeyboardButton(text="🛒 Yangi harid"), KeyboardButton(text="📋 Haridlarim")],
        [KeyboardButton(text="🔍 Haridga qo'shilish"), KeyboardButton(text="📊 Statistika")],
    ]
    
    if is_admin:
        keyboard.append([KeyboardButton(text="⚙️ Admin panel")])
    
    keyboard.append([KeyboardButton(text="ℹ️ Yordam")])
    
    return ReplyKeyboardMarkup(
        keyboard=keyboard,
        resize_keyboard=True,
        one_time_keyboard=False
    )


def get_back_button() -> ReplyKeyboardMarkup:
    """
    Ortga qaytish tugmasi
    """
    keyboard = [[KeyboardButton(text="⬅️ Ortga")]]
    
    return ReplyKeyboardMarkup(
        keyboard=keyboard,
        resize_keyboard=True
    )


def get_cancel_keyboard() -> InlineKeyboardMarkup:
    """
    Bekor qilish inline tugmasi
    """
    keyboard = [[InlineKeyboardButton(text="❌ Bekor qilish", callback_data="cancel")]]
    
    return InlineKeyboardMarkup(inline_keyboard=keyboard)


def get_confirmation_keyboard(confirm_data: str, cancel_data: str = "cancel") -> InlineKeyboardMarkup:
    """
    Tasdiqlash klaviaturasi
    """
    keyboard = [
        [
            InlineKeyboardButton(text="✅ Ha", callback_data=confirm_data),
            InlineKeyboardButton(text="❌ Yo'q", callback_data=cancel_data)
        ]
    ]
    
    return InlineKeyboardMarkup(inline_keyboard=keyboard)


def get_back_to_main_keyboard() -> InlineKeyboardMarkup:
    """
    Asosiy menyuga qaytish
    """
    keyboard = [[InlineKeyboardButton(text="🏠 Bosh menyu", callback_data="main_menu")]]
    
    return InlineKeyboardMarkup(inline_keyboard=keyboard)