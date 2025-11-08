"""
Admin - Mahsulot boshqaruvi
"""
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

from database import db
from config import logger, ADMIN_IDS
from keyboards.admin_menu import (
    get_admin_menu,
    get_product_management_keyboard,
    get_product_list_keyboard,
    get_product_actions_keyboard,
    get_firm_management_keyboard,
    get_category_management_keyboard
)
from keyboards.main_menu import get_back_to_main_keyboard
from states import AdminStates

router = Router(name="admin_products")


# ==================== ADMIN PANEL ====================

@router.message(F.text == "⚙️ Admin panel")
async def admin_panel(message: Message, state: FSMContext):
    """Admin panel asosiy menyu"""
    await state.clear()
    
    user_id = message.from_user.id
    if user_id not in ADMIN_IDS:
        await message.answer("❌ Sizda admin huquqi yo'q!")
        return
    
    text = (
        "⚙️ <b>ADMIN PANEL</b>\n\n"
        "Quyidagi bo'limlarni boshqaring:"
    )
    
    await message.answer(
        text,
        reply_markup=get_admin_menu(),
        parse_mode="HTML"
    )


@router.callback_query(F.data == "admin_menu")
async def admin_menu_callback(callback: CallbackQuery, state: FSMContext):
    """Admin menyuga qaytish"""
    await state.clear()
    
    user_id = callback.from_user.id
    if user_id not in ADMIN_IDS:
        await callback.answer("❌ Ruxsat yo'q!", show_alert=True)
        return
    
    await callback.message.edit_text(
        "⚙️ <b>ADMIN PANEL</b>",
        reply_markup=get_admin_menu(),
        parse_mode="HTML"
    )
    await callback.answer()


# ==================== MAHSULOTLAR ====================

@router.message(F.text == "📦 Mahsulotlar")
async def products_menu(message: Message):
    """Mahsulotlar boshqaruvi"""
    user_id = message.from_user.id
    if user_id not in ADMIN_IDS:
        await message.answer("❌ Sizda admin huquqi yo'q!")
        return
    
    text = (
        "📦 <b>MAHSULOTLAR BOSHQARUVI</b>\n\n"
        "Mahsulotlarni qo'shish, tahrirlash va import qilish"
    )
    
    await message.answer(
        text,
        reply_markup=get_product_management_keyboard(),
        parse_mode="HTML"
    )


@router.callback_query(F.data == "admin_product_menu")
async def products_menu_callback(callback: CallbackQuery):
    """Mahsulotlar menyusiga qaytish"""
    await callback.message.edit_text(
        "📦 <b>MAHSULOTLAR BOSHQARUVI</b>",
        reply_markup=get_product_management_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data == "admin_product_list")
async def products_list(callback: CallbackQuery, state: FSMContext):
    """Mahsulotlar ro'yxati"""
    products = await db.get_all_products(limit=100)
    
    if not products:
        await callback.message.edit_text(
            "❌ Hozircha mahsulotlar yo'q.\n\nYangi mahsulot qo'shing yoki Excel import qiling.",
            reply_markup=get_product_management_keyboard(),
            parse_mode="HTML"
        )
        await callback.answer()
        return
    
    # State ga saqlash (sahifalash uchun)
    await state.update_data(products=products, page=0)
    
    text = f"📦 <b>MAHSULOTLAR RO'YXATI</b>\n\n{len(products)} ta mahsulot topildi:"
    
    await callback.message.edit_text(
        text,
        reply_markup=get_product_list_keyboard(products, page=0),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data.startswith("admin_product_page_"))
async def products_page(callback: CallbackQuery, state: FSMContext):
    """Mahsulotlar sahifasi"""
    page = int(callback.data.split("_")[-1])
    
    data = await state.get_data()
    products = data.get('products', [])
    
    await state.update_data(page=page)
    
    text = f"📦 <b>MAHSULOTLAR RO'YXATI</b>\n\n{len(products)} ta mahsulot:"
    
    await callback.message.edit_text(
        text,
        reply_markup=get_product_list_keyboard(products, page=page),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data.startswith("admin_product_view_"))
async def product_view(callback: CallbackQuery):
    """Mahsulot ko'rish"""
    product_id = int(callback.data.split("_")[-1])
    product = await db.get_product(product_id)
    
    if not product:
        await callback.answer("❌ Mahsulot topilmadi!", show_alert=True)
        return
    
    text = (
        f"📦 <b>{product['name']}</b>\n\n"
        f"🏢 Firma: {product.get('firm_name', 'Yo\'q')}\n"
        f"📂 Kategoriya: {product.get('category_name', 'Yo\'q')}\n"
        f"💰 Narx: ${product.get('price', 0):,.2f}\n"
        f"📷 Rasm: {'✅ Bor' if product.get('photo_path') else '❌ Yo\'q'}\n\n"
    )
    
    if product.get('description'):
        text += f"📝 Ta'rif: {product['description']}\n\n"
    
    text += f"🆔 ID: {product_id}"
    
    await callback.message.edit_text(
        text,
        reply_markup=get_product_actions_keyboard(product_id),
        parse_mode="HTML"
    )
    await callback.answer()


# ==================== YANGI MAHSULOT ====================

@router.callback_query(F.data == "admin_product_add")
async def product_add_start(callback: CallbackQuery, state: FSMContext):
    """Yangi mahsulot qo'shish boshlash"""
    await state.set_state(AdminStates.product_name)
    
    text = (
        "➕ <b>YANGI MAHSULOT QO'SHISH</b>\n\n"
        "Mahsulot nomini kiriting:\n\n"
        "❌ Bekor qilish: /cancel"
    )
    
    await callback.message.edit_text(text, parse_mode="HTML")
    await callback.answer()


@router.message(AdminStates.product_name)
async def product_name_handler(message: Message, state: FSMContext):
    """Mahsulot nomi"""
    name = message.text.strip()
    
    if len(name) < 2:
        await message.answer("❌ Nom juda qisqa! Qaytadan kiriting:")
        return
    
    await state.update_data(product_name=name)
    await state.set_state(AdminStates.product_category)
    
    # Kategoriyalarni ko'rsatish
    categories = await db.get_categories()
    
    if not categories:
        text = (
            "📂 Kategoriyalar topilmadi!\n\n"
            "Avval kategoriya yarating yoki 0 kiriting (kategoriyasiz):"
        )
        await message.answer(text)
        return
    
    text = "📂 <b>KATEGORIYA TANLANG</b>\n\n"
    for cat in categories:
        text += f"{cat['id']}. {cat['name']}\n"
    
    text += "\n0 - Kategoriyasiz\n\nKategoriya ID kiriting:"
    
    await message.answer(text, parse_mode="HTML")


@router.message(AdminStates.product_category)
async def product_category_handler(message: Message, state: FSMContext):
    """Kategoriya tanlash"""
    try:
        category_id = int(message.text.strip())
        
        if category_id < 0:
            await message.answer("❌ Noto'g'ri ID! Qaytadan kiriting:")
            return
        
        if category_id > 0:
            category = await db.get_category(category_id)
            if not category:
                await message.answer("❌ Kategoriya topilmadi! Qaytadan kiriting:")
                return
        
        await state.update_data(product_category_id=category_id if category_id > 0 else None)
        await state.set_state(AdminStates.product_firm)
        
        # Firmalarni ko'rsatish
        firms = await db.get_firms()
        
        if not firms:
            text = "🏢 Firmalar topilmadi!\n\nAvval firma yarating yoki 0 kiriting (firmasiz):"
            await message.answer(text)
            return
        
        text = "🏢 <b>FIRMA TANLANG</b>\n\n"
        for firm in firms:
            text += f"{firm['id']}. {firm['name']}\n"
        
        text += "\n0 - Firmasiz\n\nFirma ID kiriting:"
        
        await message.answer(text, parse_mode="HTML")
        
    except ValueError:
        await message.answer("❌ Faqat raqam kiriting!")


@router.message(AdminStates.product_firm)
async def product_firm_handler(message: Message, state: FSMContext):
    """Firma tanlash"""
    try:
        firm_id = int(message.text.strip())
        
        if firm_id < 0:
            await message.answer("❌ Noto'g'ri ID! Qaytadan kiriting:")
            return
        
        if firm_id > 0:
            firm = await db.get_firm(firm_id)
            if not firm:
                await message.answer("❌ Firma topilmadi! Qaytadan kiriting:")
                return
        
        await state.update_data(product_firm_id=firm_id if firm_id > 0 else None)
        await state.set_state(AdminStates.product_price)
        
        await message.answer(
            "💰 <b>NARX KIRITING</b>\n\n"
            "Mahsulot narxini kiriting (dollarda):\n"
            "Misol: 12.50\n\n"
            "0 - Narxsiz",
            parse_mode="HTML"
        )
        
    except ValueError:
        await message.answer("❌ Faqat raqam kiriting!")


@router.message(AdminStates.product_price)
async def product_price_handler(message: Message, state: FSMContext):
    """Narx kiritish"""
    try:
        price = float(message.text.strip())
        
        if price < 0:
            await message.answer("❌ Narx manfiy bo'lishi mumkin emas!")
            return
        
        await state.update_data(product_price=price)
        await state.set_state(AdminStates.product_photo)
        
        await message.answer(
            "📷 <b>RASM (ixtiyoriy)</b>\n\n"
            "Mahsulot rasmini yuboring yoki\n"
            "/skip - O'tkazib yuborish",
            parse_mode="HTML"
        )
        
    except ValueError:
        await message.answer("❌ Noto'g'ri narx! Raqam kiriting (masalan: 12.50):")


@router.message(AdminStates.product_photo, F.photo)
async def product_photo_handler(message: Message, state: FSMContext):
    """Rasm qabul qilish"""
    # Eng katta rasmni olish
    photo = message.photo[-1]
    file_id = photo.file_id
    
    # TODO: Rasmni saqlash (file_id yoki yuklab olish)
    photo_path = f"photos/{file_id}.jpg"
    
    await state.update_data(product_photo_path=photo_path)
    await state.set_state(AdminStates.product_description)
    
    await message.answer(
        "📝 <b>TA'RIF (ixtiyoriy)</b>\n\n"
        "Mahsulot ta'rifini kiriting yoki\n"
        "/skip - O'tkazib yuborish",
        parse_mode="HTML"
    )


@router.message(AdminStates.product_photo, F.text == "/skip")
@router.message(AdminStates.product_photo)
async def product_photo_skip(message: Message, state: FSMContext):
    """Rasmni o'tkazib yuborish"""
    await state.update_data(product_photo_path=None)
    await state.set_state(AdminStates.product_description)
    
    await message.answer(
        "📝 <b>TA'RIF (ixtiyoriy)</b>\n\n"
        "Mahsulot ta'rifini kiriting yoki\n"
        "/skip - O'tkazib yuborish",
        parse_mode="HTML"
    )


@router.message(AdminStates.product_description, F.text == "/skip")
async def product_description_skip(message: Message, state: FSMContext):
    """Ta'rifni o'tkazib yuborish"""
    await save_product(message, state, description=None)


@router.message(AdminStates.product_description)
async def product_description_handler(message: Message, state: FSMContext):
    """Ta'rif kiritish"""
    description = message.text.strip()
    await save_product(message, state, description=description)


async def save_product(message: Message, state: FSMContext, description: str = None):
    """Mahsulotni saqlash"""
    data = await state.get_data()
    
    product_id = await db.create_product(
        name=data['product_name'],
        category_id=data.get('product_category_id'),
        firm_id=data.get('product_firm_id'),
        price=data.get('product_price', 0),
        photo_path=data.get('product_photo_path'),
        description=description
    )
    
    await state.clear()
    
    if product_id:
        text = (
            "✅ <b>MAHSULOT QO'SHILDI!</b>\n\n"
            f"📦 {data['product_name']}\n"
            f"🆔 ID: {product_id}"
        )
        
        await message.answer(
            text,
            reply_markup=get_product_management_keyboard(),
            parse_mode="HTML"
        )
    else:
        await message.answer(
            "❌ Xatolik yuz berdi! Qaytadan urinib ko'ring.",
            reply_markup=get_product_management_keyboard()
        )


# ==================== FIRMALAR ====================

@router.message(F.text == "🏢 Firmalar")
async def firms_menu(message: Message):
    """Firmalar boshqaruvi"""
    user_id = message.from_user.id
    if user_id not in ADMIN_IDS:
        await message.answer("❌ Sizda admin huquqi yo'q!")
        return
    
    text = "🏢 <b>FIRMALAR BOSHQARUVI</b>"
    
    await message.answer(
        text,
        reply_markup=get_firm_management_keyboard(),
        parse_mode="HTML"
    )


@router.callback_query(F.data == "admin_firm_add")
async def firm_add_start(callback: CallbackQuery, state: FSMContext):
    """Yangi firma qo'shish"""
    await state.set_state(AdminStates.firm_name)
    
    text = (
        "➕ <b>YANGI FIRMA QO'SHISH</b>\n\n"
        "Firma nomini kiriting:\n\n"
        "❌ Bekor qilish: /cancel"
    )
    
    await callback.message.edit_text(text, parse_mode="HTML")
    await callback.answer()


@router.message(AdminStates.firm_name)
async def firm_name_handler(message: Message, state: FSMContext):
    """Firma nomi"""
    name = message.text.strip()
    
    if len(name) < 2:
        await message.answer("❌ Nom juda qisqa! Qaytadan kiriting:")
        return
    
    firm_id = await db.create_firm(name)
    
    await state.clear()
    
    if firm_id:
        await message.answer(
            f"✅ Firma qo'shildi: <b>{name}</b>\n🆔 ID: {firm_id}",
            reply_markup=get_firm_management_keyboard(),
            parse_mode="HTML"
        )
    else:
        await message.answer(
            "❌ Xatolik! Ehtimol bunday firma allaqachon mavjud.",
            reply_markup=get_firm_management_keyboard()
        )


# ==================== KATEGORIYALAR ====================

@router.message(F.text == "📂 Kategoriyalar")
async def categories_menu(message: Message):
    """Kategoriyalar boshqaruvi"""
    user_id = message.from_user.id
    if user_id not in ADMIN_IDS:
        await message.answer("❌ Sizda admin huquqi yo'q!")
        return
    
    text = "📂 <b>KATEGORIYALAR BOSHQARUVI</b>"
    
    await message.answer(
        text,
        reply_markup=get_category_management_keyboard(),
        parse_mode="HTML"
    )


@router.callback_query(F.data == "admin_category_add")
async def category_add_start(callback: CallbackQuery, state: FSMContext):
    """Yangi kategoriya qo'shish"""
    await state.set_state(AdminStates.category_name)
    
    text = (
        "➕ <b>YANGI KATEGORIYA QO'SHISH</b>\n\n"
        "Kategoriya nomini kiriting:\n\n"
        "❌ Bekor qilish: /cancel"
    )
    
    await callback.message.edit_text(text, parse_mode="HTML")
    await callback.answer()


@router.message(AdminStates.category_name)
async def category_name_handler(message: Message, state: FSMContext):
    """Kategoriya nomi"""
    name = message.text.strip()
    
    if len(name) < 2:
        await message.answer("❌ Nom juda qisqa! Qaytadan kiriting:")
        return
    
    category_id = await db.create_category(name)
    
    await state.clear()
    
    if category_id:
        await message.answer(
            f"✅ Kategoriya qo'shildi: <b>{name}</b>\n🆔 ID: {category_id}",
            reply_markup=get_category_management_keyboard(),
            parse_mode="HTML"
        )
    else:
        await message.answer(
            "❌ Xatolik! Ehtimol bunday kategoriya allaqachon mavjud.",
            reply_markup=get_category_management_keyboard()
        )