"""
Firma lock tizimi - bir vaqtda faqat bitta user
"""
from aiogram import Router, F
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext
from datetime import datetime, timedelta
import os

from config import logger, FIRM_LOCK_TIMEOUT
from states import PurchaseStates
from keyboards.purchase_menu import (
    get_firms_keyboard,
    get_categories_keyboard,
    get_firm_navigation_keyboard
)
from utils import get_user_display_name, format_price

firm_router = Router()


# ==================== FIRMANI TANLASH ====================


@firm_router.callback_query(F.data.startswith("session_continue_"))
async def select_firm_start(callback: CallbackQuery, state: FSMContext):
    """
    Mahsulot qo'shish uchun firma tanlash
    """
    session_id = int(callback.data.split("_")[-1])
    user_id = callback.from_user.id
    
    # State ga saqlash
    await state.update_data(session_id=session_id)
    await state.set_state(PurchaseStates.selecting_firm)
    
    # TODO: Database dan firmalar va lock statuslarini olish
    # firms = await db.get_firms()
    # session = await db.get_session(session_id)
    # locked_firms = session.get('firm_locks', {})
    
    # Placeholder
    firms = [
        {'id': 1, 'name': 'ALIF SHOP'},
        {'id': 2, 'name': 'TEXNOMART'},
        {'id': 3, 'name': 'MEDIAPARK'}
    ]
    
    locked_firms = {
        2: 123456  # TEXNOMART locked by user 123456
    }
    
    if not firms:
        await callback.message.edit_text(
            "❌ Hozircha firmalar yo'q.\n\n"
            "Admin bilan bog'laning.",
            parse_mode="HTML"
        )
        await callback.answer()
        return
    
    text = (
        "🏢 <b>FIRMA TANLANG</b>\n\n"
        f"📋 Session: <code>{session_id}</code>\n\n"
        "🔒 Band qilingan firmalar boshqa userlar tomonidan band qilingan.\n"
        "Ular chiqqunicha kutishingiz kerak.\n\n"
        "Qaysi firmaga kirasiz?"
    )
    
    await callback.message.edit_text(
        text,
        reply_markup=get_firms_keyboard(firms, session_id, locked_firms),
        parse_mode="HTML"
    )
    await callback.answer()


# ==================== FIRMA LOCK ====================

@firm_router.callback_query(F.data.startswith("firm_select_"))
async def select_firm(callback: CallbackQuery, state: FSMContext):
    """
    Firmani tanlash va lock qo'yish
    """
    parts = callback.data.split("_")
    session_id = int(parts[2])
    firm_id = int(parts[3])
    user_id = callback.from_user.id
    
    logger.info(f"🏢 User {user_id} firmaga kirmoqda: {firm_id} (session: {session_id})")
    
    # TODO: Firma lock tekshirish
    # is_locked = await db.is_firm_locked(session_id, firm_id)
    # if is_locked:
    #     locked_by = await db.get_firm_locker(session_id, firm_id)
    #     await show_firm_locked_message(callback, firm_id, locked_by)
    #     return
    
    # Placeholder - lock yo'q deb hisoblaymiz
    is_locked = False
    
    if is_locked:
        await callback.answer("🔒 Bu firma band qilingan!", show_alert=True)
        return
    
    # TODO: Lock qo'yish
    # success = await db.lock_firm(session_id, firm_id, user_id)
    
    # if not success:
    #     await callback.answer("❌ Lock qo'yib bo'lmadi!", show_alert=True)
    #     return
    
    logger.info(f"🔒 Firma {firm_id} locked by user {user_id}")
    
    # State ga saqlash
    await state.update_data(
        session_id=session_id,
        current_firm_id=firm_id,
        firm_locked_at=datetime.now().isoformat()
    )
    await state.set_state(PurchaseStates.selecting_category)
    
    # TODO: Firma va kategoriyalarni olish
    # firm = await db.get_firm(firm_id)
    # categories = await db.get_categories()
    
    # Placeholder
    firm = {'id': firm_id, 'name': 'ALIF SHOP'}
    categories = [
        {'id': 1, 'name': 'Telefonlar'},
        {'id': 2, 'name': 'Noutbuklar'},
        {'id': 3, 'name': 'Aksessuarlar'}
    ]
    
    # Firma lock qilindi xabari
    await callback.message.edit_text(
        f"🔒 <b>{firm['name']}</b> sizga biriktirildi!\n\n⏳ Mahsulotlar yuborilmoqda...",
        parse_mode="HTML"
    )
    await callback.answer("🔒 Firma locked!")
    
    # ==================== MAHSULOTLARNI YUBORISH ====================
    # Session ishtirokchilariga yuborish
    
    from database import db
    
    # Session va ishtirokchilarni olish
    session = await db.get_session(session_id)
    if not session:
        await callback.answer("❌ Session topilmadi!", show_alert=True)
        return
    
    participants = session.get('participants', [])
    
    if not participants:
        await callback.message.answer("❌ Session ishtirokchilari yo'q!")
        return
    
    items = await db.get_purchase_items(session_id)
    
    if not items:
        await callback.message.answer("❌ Import qilingan mahsulotlar yo'q!")
        return
    
    # Har bir mahsulotni barcha ishtirokchilarga yuborish
    for item in items:
        product = await db.get_product(item['product_id'])
        
        if not product:
            continue
        
        # Mahsulot xabari
        text = (
            f"📦 <b>{product['name']}</b>\n"
            f"🏢 Mahsulot firma: {product.get('firm_name', 'Nomalum')}\n"
            f"🏪 Tashrif: <b>{firm['name']}</b>\n"
            f"📊 Miqdor: {item['quantity']} ta\n"
            f"💰 Narx: ${format_price(item['price'])}\n"
            f"💵 Jami: ${format_price(item['total_price'])}"
        )
        
        # Tugmalar
        from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Tasdiqlash", callback_data=f"item_confirm_{session_id}_{item['id']}"),
                InlineKeyboardButton(text="ℹ️ Info", callback_data=f"item_info_{product['id']}")
            ],
            [
                InlineKeyboardButton(text="💰 Narx", callback_data=f"item_price_{product['id']}"),
                InlineKeyboardButton(text="✏️ Yangi narx", callback_data=f"item_edit_price_{item['id']}")
            ],
            [
                InlineKeyboardButton(text="🔢 Miqdor", callback_data=f"item_edit_qty_{item['id']}")
            ]
        ])
        
        # Rasm yo'lini olish
        from utils import clean_photo_path
        photo_path = product.get('photo_path')
        if photo_path:
            photo_path = clean_photo_path(photo_path)
        
        # Barcha ishtirokchilarga yuborish
        for participant_id in participants:
            try:
                # Rasm bilan yuborish
                if photo_path and os.path.exists(photo_path):
                    try:
                        from aiogram.types import FSInputFile
                        photo = FSInputFile(photo_path)
                        sent_msg = await callback.bot.send_photo(
                            chat_id=participant_id,
                            photo=photo,
                            caption=text,
                            reply_markup=keyboard,
                            parse_mode="HTML"
                        )
                        
                        # Message tracking
                        await db.track_message(
                            session_id=session_id,
                            item_id=item['id'],
                            user_id=participant_id,
                            chat_id=participant_id,
                            message_id=sent_msg.message_id
                        )
                        continue
                    except Exception as e:
                        logger.error(f"Rasm yuborishda xato: {e}")
                
                # Faqat matn
                sent_msg = await callback.bot.send_message(
                    chat_id=participant_id,
                    text=text,
                    reply_markup=keyboard,
                    parse_mode="HTML"
                )
                
                # Message tracking
                await db.track_message(
                    session_id=session_id,
                    item_id=item['id'],
                    user_id=participant_id,
                    chat_id=participant_id,
                    message_id=sent_msg.message_id
                )
                
            except Exception as e:
                logger.error(f"User {participant_id} ga xabar yuborishda xato: {e}")
    
    # Yakuniy xabar (faqat firma tanlagan userga)
    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
    final_keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="➡️ Keyingi firma", callback_data=f"firm_next_{session_id}_{firm_id}")],
        [InlineKeyboardButton(text="🚪 Firmadan chiqish", callback_data=f"firm_exit_{session_id}_{firm_id}")],
        [InlineKeyboardButton(text="✅ Haridni yakunlash", callback_data=f"session_finish_{session_id}")]
    ])
    
    await callback.bot.send_message(
        chat_id=callback.from_user.id,
        text=f"✅ {len(items)} ta mahsulot barcha ishtirokchilarga yuborildi!\n\nTasdiqlang yoki keyingi firmaga o'ting.",
        reply_markup=final_keyboard,
        parse_mode="HTML"
    )


# ==================== LOCKED FIRMA ====================

@firm_router.callback_query(F.data.startswith("firm_locked_"))
async def show_firm_locked(callback: CallbackQuery):
    """
    Band qilingan firma haqida xabar
    """
    firm_id = int(callback.data.split("_")[-1])
    
    # TODO: Lock ma'lumotlarini olish
    # lock_info = await db.get_firm_lock_info(firm_id)
    # locked_by_user = await db.get_user(lock_info['user_id'])
    
    # Placeholder
    locked_by_user = {
        'user_id': 123456,
        'username': 'john_doe',
        'first_name': 'John'
    }
    locked_at = datetime.now() - timedelta(minutes=5)
    
    locker_name = get_user_display_name(locked_by_user)
    duration = (datetime.now() - locked_at).seconds // 60
    
    text = (
        f"🔒 <b>FIRMA BAND QILINGAN</b>\n\n"
        f"Bu firma <b>{locker_name}</b> tomonidan ishlatilmoqda.\n\n"
        f"⏱ Band qilingan: {duration} daqiqa oldin\n\n"
        f"⚠️ Iltimos, user chiqqunicha kuting.\n"
        f"Maksimal vaqt: {FIRM_LOCK_TIMEOUT // 60} daqiqa\n\n"
        f"💡 Shu vaqt ichida boshqa firmani tanlashingiz mumkin."
    )
    
    await callback.answer(text, show_alert=True)


# ==================== FIRMADAN CHIQISH ====================

@firm_router.callback_query(F.data.startswith("firm_exit_"))
async def exit_firm(callback: CallbackQuery, state: FSMContext):
    """
    Firmadan chiqish va lock ochish
    """
    parts = callback.data.split("_")
    session_id = int(parts[2])
    firm_id = int(parts[3])
    user_id = callback.from_user.id
    
    # Tasdiqlash
    # TODO: Firma ma'lumotlarini olish
    firm = {'name': 'ALIF SHOP'}  # Placeholder
    
    text = (
        f"🚪 <b>FIRMADAN CHIQISH</b>\n\n"
        f"🏢 Firma: <b>{firm['name']}</b>\n\n"
        f"Rostdan ham chiqmoqchimisiz?\n\n"
        f"✅ Lock ochiladi va boshqa userlar kira oladi.\n"
        f"📋 Tasdiqlangan mahsulotlaringiz saqlanadi."
    )
    
    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ Ha, chiqish", callback_data=f"confirm_exit_firm_{session_id}_{firm_id}"),
            InlineKeyboardButton(text="❌ Yo'q", callback_data=f"firm_stay_{session_id}_{firm_id}")
        ]
    ])
    
    await callback.message.edit_text(text, reply_markup=keyboard, parse_mode="HTML")
    await callback.answer()


@firm_router.callback_query(F.data.startswith("confirm_exit_firm_"))
async def confirm_exit_firm(callback: CallbackQuery, state: FSMContext):
    """
    Firmadan chiqishni tasdiqlash
    """
    parts = callback.data.split("_")
    session_id = int(parts[3])
    firm_id = int(parts[4])
    user_id = callback.from_user.id
    
    logger.info(f"🚪 User {user_id} chiqmoqda firmadan: {firm_id}")
    
    # TODO: Lock ochish
    # await db.unlock_firm(session_id, firm_id)
    
    # State tozalash
    await state.update_data(current_firm_id=None, firm_locked_at=None)
    
    # TODO: Tasdiqlanmagan mahsulotlar borligini tekshirish
    # pending_items = await db.get_pending_items_by_firm(session_id, firm_id)
    pending_items = []  # Placeholder
    
    if pending_items:
        items_text = f"⚠️ Diqqat: {len(pending_items)} ta tasdiqlanmagan mahsulot qoldi!\n\n"
    else:
        items_text = ""
    
    text = (
        f"✅ Siz firmadan chiqdingiz!\n\n"
        f"{items_text}"
        f"🔓 Lock ochildi - boshqa userlar kirishi mumkin.\n\n"
        f"Keyingi firmaga o'tishingiz yoki haridni yakunlashingiz mumkin."
    )
    
    # Firmalar ro'yxatiga qaytish
    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🏢 Boshqa firma", callback_data=f"session_add_products_{session_id}")],
        [InlineKeyboardButton(text="📋 Ro'yxat", callback_data=f"session_items_{session_id}")],
        [InlineKeyboardButton(text="✅ Yakunlash", callback_data=f"session_finish_{session_id}")]
    ])
    
    await callback.message.edit_text(text, reply_markup=keyboard, parse_mode="HTML")
    await callback.answer("🔓 Lock ochildi!")


@firm_router.callback_query(F.data.startswith("firm_stay_"))
async def stay_in_firm(callback: CallbackQuery, state: FSMContext):
    """
    Firmada qolish
    """
    parts = callback.data.split("_")
    session_id = int(parts[2])
    firm_id = int(parts[3])
    
    # Kategoriyalarga qaytish
    # TODO: Kategoriyalarni olish
    categories = [
        {'id': 1, 'name': 'Telefonlar'},
        {'id': 2, 'name': 'Noutbuklar'}
    ]  # Placeholder
    
    firm = {'name': 'ALIF SHOP'}  # Placeholder
    
    text = (
        f"🏢 <b>{firm['name']}</b>\n\n"
        f"📂 Kategoriya tanlang:"
    )
    
    await callback.message.edit_text(
        text,
        reply_markup=get_categories_keyboard(categories, session_id, firm_id),
        parse_mode="HTML"
    )
    await callback.answer()


# ==================== KEYINGI FIRMA ====================

@firm_router.callback_query(F.data.startswith("firm_next_"))
async def next_firm(callback: CallbackQuery, state: FSMContext):
    """
    Keyingi firmaga o'tish (lock ochish va yangi firma tanlash)
    """
    parts = callback.data.split("_")
    session_id = int(parts[2])
    current_firm_id = int(parts[3])
    user_id = callback.from_user.id
    
    logger.info(f"➡️ User {user_id} keyingi firmaga o'tmoqda")
    
    # Hozirgi firmadan lock ochish
    # TODO: await db.unlock_firm(session_id, current_firm_id)
    
    await state.update_data(current_firm_id=None, firm_locked_at=None)
    
    # Firmalar ro'yxatiga qaytish
    await select_firm_start(callback, state)


# ==================== LOCK TIMEOUT ====================

async def check_lock_timeout(session_id: int, firm_id: int) -> bool:
    """
    Lock timeout ni tekshirish
    Returns: True agar lock eskirgan bo'lsa
    """
    # TODO: Database dan lock vaqtini olish
    # lock_info = await db.get_firm_lock_info(session_id, firm_id)
    
    # if not lock_info:
    #     return True
    
    # locked_at = datetime.fromisoformat(lock_info['locked_at'])
    # now = datetime.now()
    # duration = (now - locked_at).seconds
    
    # if duration > FIRM_LOCK_TIMEOUT:
    #     # Lock eskirgan - ochish
    #     await db.unlock_firm(session_id, firm_id)
    #     logger.warning(f"⏱ Lock timeout: firma {firm_id}")
    #     return True
    
    return False


# ==================== FIRMA QIDIRUV ====================

@firm_router.callback_query(F.data.startswith("firm_search_"))
async def search_firm_start(callback: CallbackQuery, state: FSMContext):
    """
    Firmalarni qidirish
    """
    session_id = int(callback.data.split("_")[-1])
    
    await state.update_data(session_id=session_id)
    await state.set_state(PurchaseStates.searching)
    
    text = (
        "🔍 <b>FIRMA QIDIRUV</b>\n\n"
        "Firma nomini kiriting:\n\n"
        "Misol: <code>alif</code>, <code>texno</code>\n\n"
        "❌ Bekor qilish: /cancel"
    )
    
    await callback.message.edit_text(text, parse_mode="HTML")
    await callback.answer()


@firm_router.message(PurchaseStates.searching, F.text)
async def process_firm_search(message: Message, state: FSMContext):
    """
    Firma qidiruvni qayta ishlash
    """
    search_query = message.text.strip().lower()
    data = await state.get_data()
    session_id = data.get('session_id')
    
    if len(search_query) < 2:
        await message.answer("❌ Kamida 2 ta harf kiriting!")
        return
    
    # TODO: Database dan qidirish (fuzzy search)
    # from fuzzywuzzy import fuzz
    # firms = await db.get_firms()
    # matches = []
    # for firm in firms:
    #     ratio = fuzz.ratio(search_query, firm['name'].lower())
    #     if ratio > 60:
    #         matches.append((firm, ratio))
    # matches.sort(key=lambda x: x[1], reverse=True)
    
    # Placeholder
    matches = [
        ({'id': 1, 'name': 'ALIF SHOP'}, 85),
        ({'id': 2, 'name': 'TEXNOMART'}, 70)
    ]
    
    if not matches:
        await message.answer(
            f"❌ '{search_query}' bo'yicha hech narsa topilmadi.\n\n"
            f"Yana bir bor urinib ko'ring."
        )
        return
    
    # Natijalarni ko'rsatish
    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
    keyboard = []
    
    for firm, ratio in matches[:5]:  # Top 5
        keyboard.append([
            InlineKeyboardButton(
                text=f"🏢 {firm['name']} ({ratio}%)",
                callback_data=f"firm_select_{session_id}_{firm['id']}"
            )
        ])
    
    keyboard.append([InlineKeyboardButton(text="⬅️ Ortga", callback_data=f"session_add_products_{session_id}")])
    
    text = (
        f"🔍 <b>QIDIRUV NATIJALARI</b>\n\n"
        f"'{search_query}' uchun topildi: {len(matches)} ta\n\n"
        f"Firmani tanlang:"
    )
    
    await message.answer(
        text,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=keyboard),
        parse_mode="HTML"
    )
    
    await state.set_state(PurchaseStates.selecting_firm)