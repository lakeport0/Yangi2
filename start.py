"""
Start va umumiy komandalar
"""
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext

from config import logger, ADMIN_IDS
from keyboards.main_menu import get_main_menu, get_back_to_main_keyboard

common_router = Router()


@common_router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    """
    /start komandasi
    """
    await state.clear()
    
    user_id = message.from_user.id
    username = message.from_user.username
    first_name = message.from_user.first_name
    
    is_admin = user_id in ADMIN_IDS
    
    logger.info(f"👤 User started: {user_id} (@{username})")
    
    # TODO: Database ga userni saqlash
    
    welcome_text = (
        f"👋 Salom, {first_name}!\n\n"
        f"🛒 <b>Harid Bot</b>ga xush kelibsiz!\n\n"
        f"Bu bot orqali siz:\n"
        f"├ 👥 Jamoa bilan harid qilishingiz\n"
        f"├ 🔄 Real-time sinxronlashingiz\n"
        f"├ 🔒 Firmalarni boshqarishingiz\n"
        f"└ 📊 Hisobotlar olishingiz mumkin\n\n"
        f"Quyidagi tugmalardan birini tanlang:"
    )
    
    if is_admin:
        welcome_text += f"\n\n👑 Siz <b>Admin</b> sifatida kirdingiz"
    
    await message.answer(
        welcome_text,
        reply_markup=get_main_menu(is_admin=is_admin),
        parse_mode="HTML"
    )


@common_router.message(Command("help"))
@common_router.message(F.text == "ℹ️ Yordam")
async def cmd_help(message: Message):
    """
    Yordam komandasi
    """
    help_text = (
        "ℹ️ <b>YORDAM</b>\n\n"
        
        "<b>🛒 Harid qilish:</b>\n"
        "1️⃣ 'Yangi harid' tugmasini bosing\n"
        "2️⃣ Session yaratiladi va kod beriladi\n"
        "3️⃣ Kod orqali boshqalar qo'shilishi mumkin\n"
        "4️⃣ Mahsulotlarni tanlang va tasdiqlang\n"
        "5️⃣ Haridni yakunlang va hisobot oling\n\n"
        
        "<b>👥 Jamoa rejimi:</b>\n"
        "• Bir haridda bir necha user ishlashi mumkin\n"
        "• Bir user tasdiqlasa, boshqalardan ham o'chadi\n"
        "• Firmaga faqat bitta user kira oladi\n\n"
        
        "<b>🔍 Session ga qo'shilish:</b>\n"
        "• 'Haridga qo'shilish' tugmasini bosing\n"
        "• 6 raqamli kodni kiriting\n"
        "• Misol: 837492\n\n"
        
        "<b>📊 Hisobotlar:</b>\n"
        "• Harid yakunlanganda Excel fayl yuboriladi\n"
        "• Firma va user bo'yicha guruhlangan\n"
        "• Barcha ma'lumotlar saqlanadi\n\n"
        
        "<b>📱 Komandalar:</b>\n"
        "/start - Botni (qayta)boshlash\n"
        "/help - Yordam\n"
        "/mysessions - Mening sessiyalarim\n"
        "/join <kod> - Session ga qo'shilish\n\n"
        
        "❓ Savollar bo'lsa, admin bilan bog'laning"
    )
    
    await message.answer(
        help_text,
        parse_mode="HTML",
        reply_markup=get_back_to_main_keyboard()
    )


@common_router.message(Command("mysessions"))
@common_router.message(F.text == "📋 Haridlarim")
async def cmd_my_sessions(message: Message):
    """
    Mening sessiyalarim
    """
    # TODO: Database dan sessiyalarni olish
    
    text = (
        "📋 <b>Mening haridlarim</b>\n\n"
        "Bu bo'limda sizning faol va yakunlangan haridlaringiz ko'rsatiladi.\n\n"
        "⚙️ <i>Bu funksiya hali ishlab chiqilmoqda...</i>"
    )
    
    await message.answer(
        text,
        parse_mode="HTML",
        reply_markup=get_back_to_main_keyboard()
    )


@common_router.message(F.text == "📊 Statistika")
async def cmd_statistics(message: Message):
    """
    Statistika
    """
    # TODO: Database dan statistikalarni olish
    
    text = (
        "📊 <b>STATISTIKA</b>\n\n"
        "├ 🛒 Jami haridlar: N/A\n"
        "├ ✅ Yakunlangan: N/A\n"
        "├ 📦 Mahsulotlar: N/A\n"
        "└ 💰 Umumiy summa: N/A\n\n"
        "⚙️ <i>Bu funksiya hali ishlab chiqilmoqda...</i>"
    )
    
    await message.answer(
        text,
        parse_mode="HTML",
        reply_markup=get_back_to_main_keyboard()
    )


@common_router.callback_query(F.data == "main_menu")
async def back_to_main_menu(callback: CallbackQuery, state: FSMContext):
    """
    Bosh menyuga qaytish
    """
    await state.clear()
    
    user_id = callback.from_user.id
    is_admin = user_id in ADMIN_IDS
    
    await callback.message.edit_text(
        "🏠 Bosh menyu",
        reply_markup=get_main_menu(is_admin=is_admin)
    )
    await callback.answer()


@common_router.callback_query(F.data == "cancel")
async def cancel_action(callback: CallbackQuery, state: FSMContext):
    """
    Amalni bekor qilish
    """
    await state.clear()
    
    await callback.message.edit_text("❌ Bekor qilindi")
    await callback.answer()


@common_router.callback_query(F.data == "noop")
async def noop_callback(callback: CallbackQuery):
    """
    Hech narsa qilmaydigan callback (placeholder)
    """
    await callback.answer()

@common_router.message(F.text == "⬅️ Asosiy menyu")
async def back_to_main_button(message: Message, state: FSMContext):
    """
    Asosiy menyuga qaytish tugmasi
    """
    await state.clear()
    
    user_id = message.from_user.id
    is_admin = user_id in ADMIN_IDS
    
    await message.answer(
        "🏠 Bosh menyu",
        reply_markup=get_main_menu(is_admin=is_admin)
    )


@common_router.message(F.text == "⬅️ Ortga")
async def back_button(message: Message, state: FSMContext):
    """
    Ortga qaytish tugmasi
    """
    await state.clear()
    
    user_id = message.from_user.id
    is_admin = user_id in ADMIN_IDS
    
    await message.answer(
        "🏠 Bosh menyu",
        reply_markup=get_main_menu(is_admin=is_admin)
    )



# Noma'lum xabarlarni tutish
@common_router.message()
async def unknown_message(message: Message):
    """
    Noma'lum xabar
    """
    await message.answer(
        "❓ Noma'lum buyruq.\n\n"
        "Yordam uchun /help ni bosing yoki menyudan tanlang.",
        reply_markup=get_back_to_main_keyboard()
    )