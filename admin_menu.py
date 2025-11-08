"""
Admin panel klaviaturalari
"""
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from typing import List, Dict


def get_admin_menu() -> ReplyKeyboardMarkup:
    """
    Admin panel asosiy menyusi
    """
    keyboard = [
        [KeyboardButton(text="📦 Mahsulotlar"), KeyboardButton(text="🏢 Firmalar")],
        [KeyboardButton(text="📂 Kategoriyalar"), KeyboardButton(text="👥 Foydalanuvchilar")],
        [KeyboardButton(text="📊 Hisobotlar"), KeyboardButton(text="⚙️ Sozlamalar")],
        [KeyboardButton(text="⬅️ Asosiy menyu")]
    ]
    
    return ReplyKeyboardMarkup(
        keyboard=keyboard,
        resize_keyboard=True
    )


def get_product_management_keyboard() -> InlineKeyboardMarkup:
    """
    Mahsulot boshqaruvi
    """
    keyboard = [
        [InlineKeyboardButton(text="➕ Yangi mahsulot", callback_data="admin_product_add")],
        [InlineKeyboardButton(text="📋 Mahsulotlar ro'yxati", callback_data="admin_product_list")],
        [InlineKeyboardButton(text="📤 Excel import", callback_data="admin_product_import")],
        [InlineKeyboardButton(text="📷 ZIP rasm import", callback_data="admin_photo_import")],
        [InlineKeyboardButton(text="📥 Excel export", callback_data="admin_product_export")],
        [InlineKeyboardButton(text="⬅️ Ortga", callback_data="admin_menu")]
    ]
    
    return InlineKeyboardMarkup(inline_keyboard=keyboard)


def get_firm_management_keyboard() -> InlineKeyboardMarkup:
    """
    Firma boshqaruvi
    """
    keyboard = [
        [InlineKeyboardButton(text="➕ Yangi firma", callback_data="admin_firm_add")],
        [InlineKeyboardButton(text="📋 Firmalar ro'yxati", callback_data="admin_firm_list")],
        [InlineKeyboardButton(text="⬅️ Ortga", callback_data="admin_menu")]
    ]
    
    return InlineKeyboardMarkup(inline_keyboard=keyboard)


def get_category_management_keyboard() -> InlineKeyboardMarkup:
    """
    Kategoriya boshqaruvi
    """
    keyboard = [
        [InlineKeyboardButton(text="➕ Yangi kategoriya", callback_data="admin_category_add")],
        [InlineKeyboardButton(text="📋 Kategoriyalar ro'yxati", callback_data="admin_category_list")],
        [InlineKeyboardButton(text="⬅️ Ortga", callback_data="admin_menu")]
    ]
    
    return InlineKeyboardMarkup(inline_keyboard=keyboard)


def get_product_list_keyboard(products: List[Dict], page: int = 0, per_page: int = 10) -> InlineKeyboardMarkup:
    """
    Mahsulotlar ro'yxati (sahifalash bilan)
    """
    keyboard = []
    
    start = page * per_page
    end = start + per_page
    page_products = products[start:end]
    
    for product in page_products:
        keyboard.append([
            InlineKeyboardButton(
                text=f"📦 {product['name']}", 
                callback_data=f"admin_product_view_{product['id']}"
            )
        ])
    
    # Sahifalash
    nav_row = []
    if page > 0:
        nav_row.append(InlineKeyboardButton(text="◀️ Orqaga", callback_data=f"admin_product_page_{page-1}"))
    
    if end < len(products):
        nav_row.append(InlineKeyboardButton(text="Keyingi ▶️", callback_data=f"admin_product_page_{page+1}"))
    
    if nav_row:
        keyboard.append(nav_row)
    
    keyboard.append([InlineKeyboardButton(text="⬅️ Ortga", callback_data="admin_product_menu")])
    
    return InlineKeyboardMarkup(inline_keyboard=keyboard)


def get_product_actions_keyboard(product_id: int) -> InlineKeyboardMarkup:
    """
    Mahsulot amallar klaviaturasi
    """
    keyboard = [
        [
            InlineKeyboardButton(text="✏️ Tahrirlash", callback_data=f"admin_product_edit_{product_id}"),
            InlineKeyboardButton(text="🖼 Rasm", callback_data=f"admin_product_photo_{product_id}")
        ],
        [
            InlineKeyboardButton(text="💰 Narx tarixi", callback_data=f"admin_product_price_history_{product_id}"),
            InlineKeyboardButton(text="📊 Statistika", callback_data=f"admin_product_stats_{product_id}")
        ],
        [
            InlineKeyboardButton(text="🗑 O'chirish", callback_data=f"admin_product_delete_{product_id}")
        ],
        [InlineKeyboardButton(text="⬅️ Ortga", callback_data="admin_product_list")]
    ]
    
    return InlineKeyboardMarkup(inline_keyboard=keyboard)


def get_user_list_keyboard(users: List[Dict], page: int = 0, per_page: int = 10) -> InlineKeyboardMarkup:
    """
    Foydalanuvchilar ro'yxati
    """
    keyboard = []
    
    start = page * per_page
    end = start + per_page
    page_users = users[start:end]
    
    for user in page_users:
        display_name = user.get('username', user.get('first_name', f"User_{user['user_id']}"))
        role_icon = "👑" if user.get('is_admin') else "👤"
        
        keyboard.append([
            InlineKeyboardButton(
                text=f"{role_icon} {display_name}", 
                callback_data=f"admin_user_view_{user['user_id']}"
            )
        ])
    
    # Sahifalash
    nav_row = []
    if page > 0:
        nav_row.append(InlineKeyboardButton(text="◀️ Orqaga", callback_data=f"admin_user_page_{page-1}"))
    
    if end < len(users):
        nav_row.append(InlineKeyboardButton(text="Keyingi ▶️", callback_data=f"admin_user_page_{page+1}"))
    
    if nav_row:
        keyboard.append(nav_row)
    
    keyboard.append([InlineKeyboardButton(text="⬅️ Ortga", callback_data="admin_menu")])
    
    return InlineKeyboardMarkup(inline_keyboard=keyboard)