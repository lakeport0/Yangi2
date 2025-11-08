"""
Harid jarayoni klaviaturalari
"""
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from typing import List, Dict, Optional


def get_session_choice_keyboard(has_active: bool = False) -> InlineKeyboardMarkup:
    """
    Session tanlash klaviaturasi
    """
    keyboard = []
    
    if has_active:
        keyboard.append([InlineKeyboardButton(text="📋 Faol haridlarimga qaytish", callback_data="session_list_active")])
    
    keyboard.append([InlineKeyboardButton(text="🆕 Yangi harid boshlash", callback_data="session_new")])
    keyboard.append([InlineKeyboardButton(text="🔍 Kodga qo'shilish", callback_data="session_join")])
    keyboard.append([InlineKeyboardButton(text="📊 Yakunlangan haridlar", callback_data="session_list_completed")])
    keyboard.append([InlineKeyboardButton(text="🏠 Bosh menyu", callback_data="main_menu")])
    
    return InlineKeyboardMarkup(inline_keyboard=keyboard)


def get_session_list_keyboard(sessions: List[Dict], session_type: str = "active") -> InlineKeyboardMarkup:
    """
    Haridlar ro'yxati
    session_type: 'active' yoki 'completed'
    """
    keyboard = []
    
    for session in sessions:
        session_code = session.get('session_code', 'N/A')
        participants_count = len(session.get('participants', []))
        
        if session_type == "active":
            items_count = session.get('items_count', 0)
            text = f"🛒 #{session_code} | 👥 {participants_count} | 📦 {items_count}"
            callback = f"session_open_{session['id']}"
        else:
            completed_date = session.get('completed_at', '')[:10] if session.get('completed_at') else 'N/A'
            text = f"✅ #{session_code} | {completed_date} | 👥 {participants_count}"
            callback = f"session_view_{session['id']}"
        
        keyboard.append([InlineKeyboardButton(text=text, callback_data=callback)])
    
    if not sessions:
        if session_type == "active":
            keyboard.append([InlineKeyboardButton(text="🆕 Yangi harid boshlash", callback_data="session_new")])
        else:
            keyboard.append([InlineKeyboardButton(text="ℹ️ Haridlar yo'q", callback_data="noop")])
    
    keyboard.append([InlineKeyboardButton(text="⬅️ Ortga", callback_data="purchase_start")])
    
    return InlineKeyboardMarkup(inline_keyboard=keyboard)


def get_session_info_keyboard(session_id: int, is_participant: bool = True) -> InlineKeyboardMarkup:
    """
    Session ma'lumotlari klaviaturasi
    """
    keyboard = []
    
    if is_participant:
        keyboard.append([
            InlineKeyboardButton(text="🚀 Davom ettirish", callback_data=f"session_continue_{session_id}"),
            InlineKeyboardButton(text="👥 Ishtirokchilar", callback_data=f"session_participants_{session_id}")
        ])
        keyboard.append([
            InlineKeyboardButton(text="📋 Ro'yxat", callback_data=f"session_items_{session_id}"),
            InlineKeyboardButton(text="📊 Statistika", callback_data=f"session_stats_{session_id}")
        ])
        keyboard.append([
            InlineKeyboardButton(text="✅ Yakunlash", callback_data=f"session_finish_{session_id}"),
            InlineKeyboardButton(text="🚪 Chiqish", callback_data=f"session_leave_{session_id}")
        ])
    else:
        keyboard.append([InlineKeyboardButton(text="➕ Qo'shilish", callback_data=f"session_join_{session_id}")])
    
    keyboard.append([InlineKeyboardButton(text="⬅️ Ortga", callback_data="session_list_active")])
    
    return InlineKeyboardMarkup(inline_keyboard=keyboard)


def get_purchase_method_keyboard() -> InlineKeyboardMarkup:
    """
    Mahsulot qo'shish usuli
    """
    keyboard = [
        [InlineKeyboardButton(text="✋ Qo'lda tanlash", callback_data="method_manual")],
        [InlineKeyboardButton(text="📤 Excel import", callback_data="method_excel")],
        [InlineKeyboardButton(text="🔍 Qidiruv", callback_data="method_search")],
        [InlineKeyboardButton(text="⬅️ Ortga", callback_data="session_info")]
    ]
    
    return InlineKeyboardMarkup(inline_keyboard=keyboard)


def get_firms_keyboard(firms: List[Dict], session_id: int, locked_firms: Dict[int, int] = None) -> InlineKeyboardMarkup:
    """
    Firmalar klaviaturasi (lock ko'rsatkichi bilan)
    """
    keyboard = []
    locked_firms = locked_firms or {}
    
    for firm in firms:
        firm_id = firm['id']
        firm_name = firm['name']
        
        # Lock tekshirish
        if firm_id in locked_firms:
            icon = "🔒"
            callback = f"firm_locked_{firm_id}"
        else:
            icon = "🏢"
            callback = f"firm_select_{session_id}_{firm_id}"
        
        keyboard.append([InlineKeyboardButton(
            text=f"{icon} {firm_name}",
            callback_data=callback
        )])
    
    keyboard.append([InlineKeyboardButton(text="🔍 Qidiruv", callback_data=f"firm_search_{session_id}")])
    keyboard.append([InlineKeyboardButton(text="⬅️ Ortga", callback_data=f"session_info_{session_id}")])
    
    return InlineKeyboardMarkup(inline_keyboard=keyboard)


def get_categories_keyboard(categories: List[Dict], session_id: int, firm_id: int) -> InlineKeyboardMarkup:
    """
    Kategoriyalar klaviaturasi
    """
    keyboard = []
    
    for category in categories:
        keyboard.append([InlineKeyboardButton(
            text=f"📂 {category['name']}",
            callback_data=f"category_{session_id}_{firm_id}_{category['id']}"
        )])
    
    keyboard.append([InlineKeyboardButton(text="🔍 Qidiruv", callback_data=f"category_search_{session_id}_{firm_id}")])
    keyboard.append([InlineKeyboardButton(text="🚪 Firmadan chiqish", callback_data=f"firm_exit_{session_id}_{firm_id}")])
    
    return InlineKeyboardMarkup(inline_keyboard=keyboard)


def get_product_item_keyboard(item_id: int, session_id: int) -> InlineKeyboardMarkup:
    """
    Mahsulot amallar klaviaturasi
    """
    keyboard = [
        [
            InlineKeyboardButton(text="💰 Narxni ko'rish", callback_data=f"item_price_{item_id}"),
            InlineKeyboardButton(text="ℹ️ Info", callback_data=f"item_info_{item_id}")
        ],
        [
            InlineKeyboardButton(text="✏️ Miqdor", callback_data=f"item_edit_qty_{item_id}"),
            InlineKeyboardButton(text="💵 Narx", callback_data=f"item_edit_price_{item_id}")
        ],
        [
            InlineKeyboardButton(text="✅ Tasdiqlash", callback_data=f"item_confirm_{session_id}_{item_id}")
        ]
    ]
    
    return InlineKeyboardMarkup(inline_keyboard=keyboard)


def get_quantity_keyboard(item_id: int) -> InlineKeyboardMarkup:
    """
    Miqdor tanlash
    """
    keyboard = [
        [
            InlineKeyboardButton(text="10", callback_data=f"qty_{item_id}_10"),
            InlineKeyboardButton(text="25", callback_data=f"qty_{item_id}_25"),
            InlineKeyboardButton(text="50", callback_data=f"qty_{item_id}_50")
        ],
        [
            InlineKeyboardButton(text="100", callback_data=f"qty_{item_id}_100"),
            InlineKeyboardButton(text="200", callback_data=f"qty_{item_id}_200"),
            InlineKeyboardButton(text="✏️ Boshqa", callback_data=f"qty_{item_id}_custom")
        ],
        [InlineKeyboardButton(text="❌ Bekor qilish", callback_data=f"item_cancel_{item_id}")]
    ]
    
    return InlineKeyboardMarkup(inline_keyboard=keyboard)


def get_firm_navigation_keyboard(session_id: int, firm_id: int, has_more_firms: bool = True) -> InlineKeyboardMarkup:
    """
    Firma navigatsiya
    """
    keyboard = []
    
    if has_more_firms:
        keyboard.append([InlineKeyboardButton(text="➡️ Keyingi firma", callback_data=f"firm_next_{session_id}_{firm_id}")])
    
    keyboard.append([
        InlineKeyboardButton(text="📋 Ro'yxat", callback_data=f"session_items_{session_id}"),
        InlineKeyboardButton(text="📊 Statistika", callback_data=f"session_stats_{session_id}")
    ])
    
    keyboard.append([InlineKeyboardButton(text="✅ Yakunlash", callback_data=f"session_finish_{session_id}")])
    keyboard.append([InlineKeyboardButton(text="🚪 Chiqish", callback_data=f"firm_exit_{session_id}_{firm_id}")])
    
    return InlineKeyboardMarkup(inline_keyboard=keyboard)


def get_finish_confirmation_keyboard(session_id: int) -> InlineKeyboardMarkup:
    """
    Yakunlash tasdiqlash
    """
    keyboard = [
        [
            InlineKeyboardButton(text="✅ Ha, yakunlash", callback_data=f"confirm_finish_{session_id}"),
            InlineKeyboardButton(text="❌ Yo'q", callback_data=f"session_info_{session_id}")
        ]
    ]
    
    return InlineKeyboardMarkup(inline_keyboard=keyboard)