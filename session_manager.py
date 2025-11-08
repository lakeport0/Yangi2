"""
Session boshqaruvi - yaratish, qo'shilish, ko'rish
"""
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from database import db

from config import logger
from states import PurchaseStates
from keyboards.purchase_menu import (
    get_session_choice_keyboard,
    get_session_list_keyboard,
    get_session_info_keyboard
)
from keyboards.main_menu import get_back_to_main_keyboard
from utils import generate_session_code, validate_session_code, get_user_display_name

session_router = Router()


# ==================== YANGI HARID ====================

@session_router.message(F.text == "🛒 Yangi harid")
async def new_purchase_start(message: Message, state: FSMContext):
    """
    Yangi harid boshlash
    """
    await state.clear()
    
    # Faol sessiyalarni tekshirish
    user_id = message.from_user.id
    sessions = await db.get_user_sessions(user_id, status='active')
    has_active = len(sessions) > 0
    
    text = (
        "🛒 <b>HARID BO'LIMI</b>\n\n"
        "Nima qilmoqchisiz?"
    )
    
    await message.answer(
        text,
        reply_markup=get_session_choice_keyboard(has_active=has_active),
        parse_mode="HTML"
    )


@session_router.callback_query(F.data == "session_new")
async def create_new_session(callback: CallbackQuery, state: FSMContext):
    """
    Yangi session yaratish
    """
    user_id = callback.from_user.id
    username = callback.from_user.username
    first_name = callback.from_user.first_name
    
    # Session code generatsiya
    session_code = generate_session_code()
    
    logger.info(f"📝 Yangi session yaratilmoqda: {session_code} by {user_id}")
    
    # Database ga session yaratish
    from database import db
    session_id = await db.create_session(
        session_code=session_code,
        creator_user_id=user_id
    )
    
    if not session_id:
        await callback.answer("❌ Session yaratishda xato!", show_alert=True)
        return
    
    # State ga saqlash
    await state.update_data(
        session_id=session_id,
        session_code=session_code,
        is_creator=True
    )
    await state.set_state(PurchaseStates.choosing_session)
    
    text = (
        "✅ <b>Yangi harid yaratildi!</b>\n\n"
        f"🔑 Session kodi: <code>{session_code}</code>\n\n"
        f"👥 Bu kodga boshqa userlar qo'shilishi mumkin.\n"
        f"Ularga kodni yuboring:\n"
        f"<code>/join {session_code}</code>\n\n"
        f"📝 Endi mahsulotlarni tanlashingiz mumkin."
    )
    
    # Inline tugmalar
    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="➕ Mahsulot qo'shish", callback_data=f"session_add_products_{session_id}")],
        [InlineKeyboardButton(text="📋 Session ma'lumotlari", callback_data=f"session_info_{session_id}")],
        [InlineKeyboardButton(text="🏠 Bosh menyu", callback_data="main_menu")]
    ])
    
    await callback.message.edit_text(text, reply_markup=keyboard, parse_mode="HTML")
    await callback.answer("✅ Session yaratildi!")


# ==================== SESSION GA QO'SHILISH ====================

@session_router.message(F.text == "🔍 Haridga qo'shilish")
@session_router.callback_query(F.data == "session_join")
async def join_session_start(message_or_callback, state: FSMContext):
    """
    Session ga qo'shilish - kod so'rash
    """
    await state.clear()
    await state.set_state(PurchaseStates.entering_session_code)
    
    text = (
        "🔍 <b>HARIDGA QO'SHILISH</b>\n\n"
        "6 raqamli session kodini kiriting:\n\n"
        "Misol: <code>837492</code>\n\n"
        "❌ Bekor qilish: /cancel"
    )
    
    if isinstance(message_or_callback, Message):
        await message_or_callback.answer(text, parse_mode="HTML")
    else:
        await message_or_callback.message.edit_text(text, parse_mode="HTML")
        await message_or_callback.answer()


@session_router.message(Command("join"))
async def join_with_command(message: Message, state: FSMContext):
    """
    /join 123456 komandasi bilan qo'shilish
    """
    try:
        # Kodni ajratib olish
        parts = message.text.split()
        if len(parts) < 2:
            await join_session_start(message, state)
            return
        
        session_code = parts[1].strip()
        
        # Validatsiya
        is_valid, code, error_msg = validate_session_code(session_code)
        
        if not is_valid:
            await message.answer(f"{error_msg}\n\nTo'g'ri format: /join 837492")
            return
        
        # Session ga qo'shilish
        await process_join_session(message, state, code)
        
    except Exception as e:
        logger.error(f"Join command xatosi: {e}")
        await message.answer("❌ Xatolik yuz berdi!")


@session_router.message(PurchaseStates.entering_session_code)
async def process_session_code(message: Message, state: FSMContext):
    """
    Kiritilgan kodni qayta ishlash
    """
    session_code = message.text.strip()
    
    # Validatsiya
    is_valid, code, error_msg = validate_session_code(session_code)
    
    if not is_valid:
        await message.answer(error_msg)
        return
    
    await process_join_session(message, state, code)


async def process_join_session(message: Message, state: FSMContext, session_code: str):
    """
    Session ga qo'shilish jarayoni
    """
    user_id = message.from_user.id
    
    logger.info(f"🔍 User {user_id} qo'shilmoqda: {session_code}")
    
    # TODO: Database dan sessionni topish
    # session = await db.get_session_by_code(session_code)
    
    # Placeholder - session mavjud deb hisoblaymiz
    session = {
        'id': 1,
        'session_code': session_code,
        'creator_user_id': 123456,
        'participants': [123456],
        'status': 'active',
        'items_count': 5
    }
    
    if not session:
        await message.answer(
            f"❌ Session <code>{session_code}</code> topilmadi!\n\n"
            f"Kodni tekshiring yoki yangi harid boshlang.",
            parse_mode="HTML"
        )
        return
    
    if session['status'] != 'active':
        await message.answer(
            f"⚠️ Session <code>{session_code}</code> allaqachon yakunlangan!\n\n"
            f"Yakunlangan haridlarni 'Haridlarim' bo'limida ko'rishingiz mumkin.",
            parse_mode="HTML"
        )
        return
    
    # Allaqachon ishtirokchimi?
    is_participant = user_id in session['participants']
    
    if is_participant:
        text = (
            f"ℹ️ Siz allaqachon session <code>{session_code}</code> da ishtirokchisiz!\n\n"
            f"📦 Mahsulotlar: {session['items_count']} ta\n"
            f"👥 Ishtirokchilar: {len(session['participants'])} ta\n\n"
            f"Davom ettiring:"
        )
    else:
        # TODO: Database ga ishtirokchi qo'shish
        # await db.add_participant(session['id'], user_id)
        
        text = (
            f"✅ Siz session <code>{session_code}</code> ga qo'shildingiz!\n\n"
            f"📦 Mahsulotlar: {session['items_count']} ta\n"
            f"👥 Ishtirokchilar: {len(session['participants']) + 1} ta\n\n"
            f"Nima qilmoqchisiz?"
        )
        
        logger.info(f"✅ User {user_id} qo'shildi: {session_code}")
    
    # State ga saqlash
    await state.update_data(
        session_id=session['id'],
        session_code=session_code,
        is_creator=False
    )
    await state.set_state(PurchaseStates.choosing_session)
    
    await message.answer(
        text,
        reply_markup=get_session_info_keyboard(session['id'], is_participant=True),
        parse_mode="HTML"
    )


# ==================== SESSION MA'LUMOTLARI ====================

@session_router.callback_query(F.data.startswith("session_info_"))
async def show_session_info(callback: CallbackQuery, state: FSMContext):
    """
    Session ma'lumotlarini ko'rsatish
    """
    session_id = int(callback.data.split("_")[-1])
    user_id = callback.from_user.id
    
    # TODO: Database dan sessionni olish
    # session = await db.get_session(session_id)
    # participants = await db.get_session_participants(session_id)
    # items = await db.get_session_items(session_id)
    
    # Placeholder
    session = {
        'id': session_id,
        'session_code': '837492',
        'creator_user_id': 123456,
        'status': 'active'
    }
    
    participants = [
        {'user_id': 123456, 'username': 'user1', 'first_name': 'John'},
        {'user_id': 789012, 'username': 'user2', 'first_name': 'Jane'}
    ]
    
    items_count = 5
    total_amount = 1250.50
    
    is_participant = user_id in [p['user_id'] for p in participants]
    is_creator = user_id == session['creator_user_id']
    
    # Ishtirokchilar ro'yxati
    participants_text = "\n".join([
        f"{'👑' if p['user_id'] == session['creator_user_id'] else '👤'} {get_user_display_name(p)}"
        for p in participants
    ])
    
    text = (
        f"ℹ️ <b>SESSION MA'LUMOTLARI</b>\n\n"
        f"🔑 Kod: <code>{session['session_code']}</code>\n"
        f"📊 Status: {'🟢 Faol' if session['status'] == 'active' else '✅ Yakunlangan'}\n\n"
        f"📦 <b>Mahsulotlar:</b> {items_count} ta\n"
        f"💰 <b>Jami:</b> ${total_amount:,.2f}\n\n"
        f"👥 <b>Ishtirokchilar ({len(participants)} ta):</b>\n"
        f"{participants_text}\n\n"
    )
    
    if is_creator:
        text += "👑 <i>Siz yaratuvchisiz</i>"
    elif is_participant:
        text += "✅ <i>Siz ishtirokchisiz</i>"
    
    await callback.message.edit_text(
        text,
        reply_markup=get_session_info_keyboard(session_id, is_participant=is_participant),
        parse_mode="HTML"
    )
    await callback.answer()


@session_router.callback_query(F.data.startswith("session_participants_"))
async def show_participants(callback: CallbackQuery):
    """
    Ishtirokchilarni batafsil ko'rsatish
    """
    session_id = int(callback.data.split("_")[-1])
    
    # TODO: Database dan ishtirokchilarni olish
    participants = [
        {'user_id': 123456, 'username': 'user1', 'first_name': 'John', 'confirmed_count': 3},
        {'user_id': 789012, 'username': 'user2', 'first_name': 'Jane', 'confirmed_count': 2}
    ]
    
    text = "👥 <b>ISHTIROKCHILAR</b>\n\n"
    
    for i, p in enumerate(participants, 1):
        icon = "👑" if i == 1 else "👤"  # Birinchi - yaratuvchi
        name = get_user_display_name(p)
        confirmed = p.get('confirmed_count', 0)
        
        text += f"{icon} {name}\n"
        text += f"   └ ✅ Tasdiqlangan: {confirmed} ta\n\n"
    
    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⬅️ Ortga", callback_data=f"session_info_{session_id}")]
    ])
    
    await callback.message.edit_text(text, reply_markup=keyboard, parse_mode="HTML")
    await callback.answer()


@session_router.callback_query(F.data.startswith("session_items_"))
async def show_session_items(callback: CallbackQuery):
    """
    Session mahsulotlari ro'yxati
    """
    session_id = int(callback.data.split("_")[-1])
    
    # Database dan mahsulotlarni olish
    items = await db.get_purchase_items(session_id)
    
    if not items:
        text = (
            "📋 <b>MAHSULOTLAR RO'YXATI</b>\n\n"
            "❌ Hozircha mahsulotlar yo'q.\n\n"
            "➕ Mahsulot qo'shish uchun firmaga kiring."
        )
    else:
        text = "📋 <b>MAHSULOTLAR RO'YXATI</b>\n\n"
        
        total_amount = 0
        for i, item in enumerate(items, 1):
            product_name = item.get('product_name', 'Nomalum')
            firm_name = item.get('firm_name', 'Nomalum')
            quantity = item.get('quantity', 0)
            price = item.get('price', 0)
            total_price = item.get('total_price', 0)
            
            text += (
                f"{i}. 📦 <b>{product_name}</b>\n"
                f"   🏢 {firm_name}\n"
                f"   📊 {quantity} ta × ${price:,.2f} = ${total_price:,.2f}\n\n"
            )
            
            total_amount += total_price
        
        text += f"💰 <b>Jami:</b> ${total_amount:,.2f}"
    
    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="➕ Mahsulot qo'shish", callback_data=f"session_add_products_{session_id}")],
        [InlineKeyboardButton(text="⬅️ Ortga", callback_data=f"session_info_{session_id}")]
    ])
    
    await callback.message.edit_text(text, reply_markup=keyboard, parse_mode="HTML")
    await callback.answer()


@session_router.callback_query(F.data.startswith("session_stats_"))
async def show_session_stats(callback: CallbackQuery):
    """
    Session statistikasi
    """
    session_id = int(callback.data.split("_")[-1])
    
    # TODO: Database dan statistikani olish
    
    text = (
        "📊 <b>STATISTIKA</b>\n\n"
        "📦 <b>Mahsulotlar:</b>\n"
        "├ Jami: 5 ta\n"
        "├ Tasdiqlangan: 3 ta\n"
        "└ Kutilayotgan: 2 ta\n\n"
        "💰 <b>Summa:</b>\n"
        "├ Tasdiqlangan: $1,250.50\n"
        "└ Kutilayotgan: $450.25\n\n"
        "👥 <b>Ishtirokchilar:</b> 2 ta\n\n"
        "⚙️ <i>Bu funksiya hali ishlab chiqilmoqda...</i>"
    )
    
    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⬅️ Ortga", callback_data=f"session_info_{session_id}")]
    ])
    
    await callback.message.edit_text(text, reply_markup=keyboard, parse_mode="HTML")
    await callback.answer()


# ==================== SESSION DAN CHIQISH ====================

@session_router.callback_query(F.data.startswith("session_leave_"))
async def leave_session(callback: CallbackQuery, state: FSMContext):
    """
    Session dan chiqish
    """
    session_id = int(callback.data.split("_")[-1])
    user_id = callback.from_user.id
    
    # Tasdiqlash
    text = (
        "⚠️ <b>SESSION DAN CHIQISH</b>\n\n"
        "Rostdan ham chiqmoqchimisiz?\n\n"
        "❗️ Tasdiqlangan mahsulotlaringiz saqlanadi,\n"
        "lekin endi bu sessiondagi yangi o'zgarishlarni ko'ra olmaysiz."
    )
    
    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ Ha, chiqish", callback_data=f"confirm_leave_{session_id}"),
            InlineKeyboardButton(text="❌ Yo'q", callback_data=f"session_info_{session_id}")
        ]
    ])
    
    await callback.message.edit_text(text, reply_markup=keyboard, parse_mode="HTML")
    await callback.answer()


@session_router.callback_query(F.data.startswith("confirm_leave_"))
async def confirm_leave_session(callback: CallbackQuery, state: FSMContext):
    """
    Chiqishni tasdiqlash
    """
    session_id = int(callback.data.split("_")[-1])
    user_id = callback.from_user.id
    
    logger.info(f"🚪 User {user_id} chiqmoqda session {session_id} dan")
    
    # TODO: Database dan ishtirokchini o'chirish
    # await db.remove_participant(session_id, user_id)
    
    await state.clear()
    
    await callback.message.edit_text(
        "✅ Siz session dan chiqdingiz.\n\n"
        "Tasdiqlangan mahsulotlaringiz hisobotda qoladi.",
        reply_markup=get_back_to_main_keyboard()
    )
    await callback.answer()


# ==================== SESSION RO'YXATI ====================

@session_router.callback_query(F.data == "session_list_active")
async def list_active_sessions(callback: CallbackQuery):
    """
    Faol sessiyalar ro'yxati
    """
    user_id = callback.from_user.id
    
    # TODO: Database dan faol sessiyalarni olish
    # sessions = await db.get_user_active_sessions(user_id)
    
    # Placeholder
    sessions = [
        {'id': 1, 'session_code': '837492', 'participants': [user_id], 'items_count': 5},
        {'id': 2, 'session_code': '246813', 'participants': [user_id, 123], 'items_count': 3}
    ]
    
    if not sessions:
        text = (
            "📋 <b>FAOL HARIDLAR</b>\n\n"
            "❌ Sizda faol haridlar yo'q.\n\n"
            "Yangi harid boshlang yoki kodga qo'shiling!"
        )
    else:
        text = f"📋 <b>FAOL HARIDLAR ({len(sessions)} ta)</b>\n\n"
    
    await callback.message.edit_text(
        text,
        reply_markup=get_session_list_keyboard(sessions, session_type="active"),
        parse_mode="HTML"
    )
    await callback.answer()


@session_router.callback_query(F.data == "session_list_completed")
async def list_completed_sessions(callback: CallbackQuery):
    """
    Yakunlangan sessiyalar ro'yxati
    """
    user_id = callback.from_user.id
    
    # TODO: Database dan yakunlangan sessiyalarni olish
    sessions = []  # Placeholder
    
    text = (
        "✅ <b>YAKUNLANGAN HARIDLAR</b>\n\n"
        "❌ Hozircha yakunlangan haridlar yo'q."
    )
    
    await callback.message.edit_text(
        text,
        reply_markup=get_session_list_keyboard(sessions, session_type="completed"),
        parse_mode="HTML"
    )
    await callback.answer()


@session_router.callback_query(F.data.startswith("session_open_"))
async def open_session(callback: CallbackQuery, state: FSMContext):
    """
    Faol sessionni ochish
    """
    session_id = int(callback.data.split("_")[-1])
    
    # State ga saqlash
    await state.update_data(session_id=session_id)
    
    # Session ma'lumotlarini ko'rsatish
    await show_session_info(callback, state)