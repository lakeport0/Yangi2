"""
Mahsulot tanlash va ro'yxatga qo'shish
"""
from aiogram import Router, F
from aiogram.types import CallbackQuery, Message, FSInputFile
from aiogram.fsm.context import FSMContext
from fuzzywuzzy import fuzz
import os

from config import logger
from states import PurchaseStates
from keyboards.purchase_menu import (
    get_categories_keyboard,
    get_product_item_keyboard,
    get_quantity_keyboard
)
from utils import format_price, clean_photo_path

product_router = Router()

product_router = Router()


# ==================== MAHSULOT QO'SHISH USULI ====================

@product_router.callback_query(F.data.startswith("session_add_products_"))
async def session_add_products_menu(callback: CallbackQuery, state: FSMContext):
    """
    Mahsulot qo'shish usulini tanlash
    """
    session_id = int(callback.data.split("_")[-1])
    
    await state.update_data(session_id=session_id)
    
    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🏢 Firmadan tanlash", callback_data=f"session_continue_{session_id}")],
        [InlineKeyboardButton(text="📤 Excel import", callback_data=f"purchase_excel_import_{session_id}")],
        [InlineKeyboardButton(text="🔍 Qidiruv", callback_data=f"global_search_{session_id}")],
        [InlineKeyboardButton(text="⬅️ Ortga", callback_data=f"session_info_{session_id}")]
    ])
    
    text = (
        "➕ <b>MAHSULOT QO'SHISH</b>\n\n"
        "Qanday usulda mahsulot qo'shasiz?"
    )
    
    await callback.message.edit_text(
        text,
        reply_markup=keyboard,
        parse_mode="HTML"
    )
    await callback.answer()


@product_router.callback_query(F.data.startswith("purchase_excel_import_"))
async def purchase_excel_import_start(callback: CallbackQuery, state: FSMContext):
    """
    Harid uchun Excel import boshlash
    """
    session_id = int(callback.data.split("_")[-1])
    
    await state.update_data(session_id=session_id)
    await state.set_state(PurchaseStates.waiting_excel_file)
    
    text = (
        "📤 <b>EXCEL IMPORT</b>\n\n"
        "Excel faylni yuboring:\n\n"
        "<b>Format:</b>\n"
        "• Mahsulot ID | Miqdor\n"
        "yoki\n"
        "• Mahsulot nomi | Miqdor\n\n"
        "<b>Misol:</b>\n"
        "123 | 10\n"
        "Samsung Galaxy | 5\n\n"
        "❌ Bekor qilish: /cancel"
    )
    
    await callback.message.edit_text(text, parse_mode="HTML")
    await callback.answer()


@product_router.message(PurchaseStates.waiting_excel_file, F.document)
async def process_purchase_excel(message: Message, state: FSMContext):
    """
    Harid Excel faylni qayta ishlash
    """
    from aiogram.types import Document
    document: Document = message.document
    
    # Fayl turini tekshirish
    if not document.file_name.endswith(('.xlsx', '.xls', '.csv')):
        await message.answer("❌ Faqat Excel/CSV fayl (.xlsx, .xls, .csv) yuboring!")
        return
    
    await message.answer("⏳ Fayl qayta ishlanmoqda...")
    
    try:
        # Faylni yuklab olish
        file = await message.bot.get_file(document.file_id)
        file_path = f"data/temp_{document.file_name}"
        
        # Papka yaratish
        os.makedirs("data", exist_ok=True)
        
        # Faylni saqlash
        await message.bot.download_file(file.file_path, file_path)
        
        # Excel o'qish
        import pandas as pd
        
        if file_path.endswith('.csv'):
            df = pd.read_csv(file_path)
        else:
            df = pd.read_excel(file_path)
        
        # Ustunlarni tekshirish
        if len(df.columns) < 2:
            await message.answer("❌ Fayl formatida xatolik! Kamida 2 ustun kerak.")
            os.remove(file_path)
            return
        
        # Birinchi 2 ustunni olish
        df = df.iloc[:, :2]
        df.columns = ['product', 'quantity']
        
        data = await state.get_data()
        session_id = data.get('session_id')
        user_id = message.from_user.id
        
        # Import qilish
        success_count = 0
        error_count = 0
        errors = []
        
        from database import db
        
        for index, row in df.iterrows():
            try:
                product_identifier = str(row['product']).strip()
                quantity = int(row['quantity']) if pd.notna(row['quantity']) else 1
                
                if quantity <= 0:
                    error_count += 1
                    errors.append(f"Qator {index + 2}: Miqdor noto'g'ri")
                    continue
                
                # Mahsulot topish (ID yoki nom bo'yicha)
                product = None
                
                if product_identifier.isdigit():
                    product = await db.get_product(int(product_identifier))
                
                if not product:
                    products = await db.get_all_products()
                    product = next(
                        (p for p in products if p['name'].lower() == product_identifier.lower()),
                        None
                    )
                
                if not product:
                    error_count += 1
                    errors.append(f"Qator {index + 2}: Mahsulot topilmadi - {product_identifier}")
                    continue
                
                # Purchase item qo'shish
                item_id = await db.add_purchase_item(
                    session_id=session_id,
                    product_id=product['id'],
                    quantity=quantity,
                    price=product.get('price', 0),
                    user_id=user_id
                )
                
                if item_id:
                    success_count += 1
                else:
                    error_count += 1
                    errors.append(f"Qator {index + 2}: Database xatosi")
                    
            except Exception as e:
                error_count += 1
                errors.append(f"Qator {index + 2}: {str(e)}")
                logger.error(f"Excel import xatosi qator {index + 2}: {e}")
        
        # Faylni o'chirish
        os.remove(file_path)
        
        # Natija xabari
        result_text = (
            f"✅ <b>IMPORT YAKUNLANDI</b>\n\n"
            f"✅ Muvaffaqiyatli: {success_count} ta\n"
            f"❌ Xatolar: {error_count} ta\n"
        )
        
        if errors and len(errors) <= 5:
            result_text += f"\n<b>Xatolar:</b>\n" + "\n".join(errors[:5])
        elif errors:
            result_text += f"\n<b>Birinchi 5 xato:</b>\n" + "\n".join(errors[:5])
        
        result_text += f"\n\n⏳ Mahsulotlar yuborilmoqda..."
        
        await message.answer(result_text, parse_mode="HTML")
        
        # ==================== FIRMAGA YO'NALTIRISH ====================
        
        if success_count > 0:
            await state.update_data(
                session_id=session_id,
                imported_count=success_count
            )
            await state.set_state(PurchaseStates.selecting_firm)
            
            # Firmalarni olish
            firms = await db.get_firms()
            
            if not firms:
                await message.answer("❌ Hozircha firmalar yo'q!\n\nAdmin bilan bog'laning.")
                await state.clear()
                return
            
            # Session va lock statuslarini olish
            session = await db.get_session(session_id)
            locked_firms = {}  # TODO: session.get('firm_locks', {}) if session else {}
            
            text = (
                f"✅ {success_count} ta mahsulot import qilindi!\n\n"
                f"🏢 <b>FIRMA TANLANG</b>\n\n"
                f"Mahsulotlarni tasdiqlash uchun firmani tanlang.\n\n"
                f"🔒 Band: boshqa userlar ishlatmoqda\n\n"
                f"Qaysi firmaga kirasiz?"
            )
            
            from keyboards.purchase_menu import get_firms_keyboard
            
            await message.answer(
                text,
                reply_markup=get_firms_keyboard(firms, session_id, locked_firms),
                parse_mode="HTML"
            )
        else:
            # Xatolar bo'lsa
            from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
            final_keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="🔄 Qayta", callback_data=f"purchase_excel_import_{session_id}")],
                [InlineKeyboardButton(text="🏠 Bosh menyu", callback_data="main_menu")]
            ])
            
            await message.answer("❌ Hech narsa import qilinmadi!", reply_markup=final_keyboard)
            await state.clear()
        
    except Exception as e:
        logger.error(f"Excel import xatosi: {e}")
        await message.answer(f"❌ Xatolik yuz berdi: {str(e)}")
        
        if os.path.exists(file_path):
            os.remove(file_path)
        
        await state.clear()


# ==================== KATEGORIYA TANLASH ====================

@product_router.callback_query(F.data.startswith("category_"))
async def select_category(callback: CallbackQuery, state: FSMContext):
    """
    Kategoriya tanlash va mahsulotlarni ko'rsatish
    """
    parts = callback.data.split("_")
    session_id = int(parts[1])
    firm_id = int(parts[2])
    category_id = int(parts[3])
    
    logger.info(f"📂 Kategoriya tanlandi: {category_id} (session: {session_id}, firm: {firm_id})")
    
    await state.update_data(
        session_id=session_id,
        current_firm_id=firm_id,
        category_id=category_id,
        current_page=0
    )
    await state.set_state(PurchaseStates.selecting_product)
    
    # TODO: Database dan mahsulotlarni olish
    # products = await db.get_products_by_category(category_id)
    # category = await db.get_category(category_id)
    
    # Placeholder
    products = [
        {
            'id': 1,
            'name': 'Samsung Galaxy A54',
            'price': 250.0,
            'previous_price': 260.0,
            'cheapest_price': 245.0,
            'firm_id': firm_id,
            'firm_name': 'ALIF SHOP',
            'photo_path': None
        },
        {
            'id': 2,
            'name': 'iPhone 15 Pro',
            'price': 999.0,
            'previous_price': 1050.0,
            'cheapest_price': 980.0,
            'firm_id': firm_id,
            'firm_name': 'ALIF SHOP',
            'photo_path': None
        }
    ]
    
    category = {'name': 'Telefonlar'}
    
    if not products:
        await callback.message.edit_text(
            f"📂 <b>{category['name']}</b>\n\n"
            f"❌ Bu kategoriyada mahsulotlar yo'q.\n\n"
            f"Boshqa kategoriya tanlang.",
            parse_mode="HTML"
        )
        await callback.answer()
        return
    
    # Mahsulotlarni rasmlar bo'yicha saralash
    products_with_photo = [p for p in products if p.get('photo_path')]
    products_without_photo = [p for p in products if not p.get('photo_path')]
    sorted_products = products_with_photo + products_without_photo
    
    await state.update_data(category_products=sorted_products)
    
    # Kategoriya xabarini yuborish
    text = (
        f"📂 <b>{category['name']}</b>\n\n"
        f"📦 Jami: {len(sorted_products)} ta mahsulot\n"
        f"🖼 Rasmli: {len(products_with_photo)} ta\n\n"
        f"⬇️ Mahsulotlar yuborilmoqda..."
    )
    
    await callback.message.edit_text(text, parse_mode="HTML")
    
    # Har bir mahsulotni alohida yuborish
    per_page = 5
    page = 0
    start_idx = page * per_page
    end_idx = start_idx + per_page
    page_products = sorted_products[start_idx:end_idx]
    
    for i, product in enumerate(page_products, start=1):
        await send_product_message(
            callback.bot,
            callback.from_user.id,
            product,
            session_id,
            firm_id,
            index=start_idx + i
        )
    
    # Sahifalash klaviaturasi
    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
    keyboard = []
    nav_buttons = []
    
    if end_idx < len(sorted_products):
        nav_buttons.append(InlineKeyboardButton(text="Keyingi ▶️", callback_data=f"product_page_{session_id}_{firm_id}_{category_id}_{page+1}"))
    
    if nav_buttons:
        keyboard.append(nav_buttons)
    
    keyboard.append([InlineKeyboardButton(text="🔍 Qidiruv", callback_data=f"category_search_{session_id}_{firm_id}")])
    keyboard.append([InlineKeyboardButton(text="⬅️ Ortga", callback_data=f"firm_select_{session_id}_{firm_id}")])
    
    await callback.message.answer(
        "📄 Sahifalash:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=keyboard)
    )
    
    await callback.answer()


# ==================== SAHIFALASH ====================

@product_router.callback_query(F.data.startswith("product_page_"))
async def navigate_product_page(callback: CallbackQuery, state: FSMContext):
    """
    Mahsulotlar sahifasini o'zgartirish
    """
    parts = callback.data.split("_")
    session_id = int(parts[2])
    firm_id = int(parts[3])
    category_id = int(parts[4])
    page = int(parts[5])
    
    data = await state.get_data()
    products = data.get('category_products', [])
    
    if not products:
        await callback.answer("❌ Mahsulotlar topilmadi!", show_alert=True)
        return
    
    await state.update_data(current_page=page)
    
    per_page = 5
    start_idx = page * per_page
    end_idx = start_idx + per_page
    page_products = products[start_idx:end_idx]
    
    # Eski navigatsiya xabarini o'chirish
    try:
        await callback.message.delete()
    except:
        pass
    
    # Yangi sahifa mahsulotlarini yuborish
    for i, product in enumerate(page_products, start=1):
        await send_product_message(
            callback.bot,
            callback.from_user.id,
            product,
            session_id,
            firm_id,
            index=start_idx + i
        )
    
    # Yangi navigatsiya
    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
    keyboard = []
    nav_buttons = []
    
    if page > 0:
        nav_buttons.append(InlineKeyboardButton(text="◀️ Orqaga", callback_data=f"product_page_{session_id}_{firm_id}_{category_id}_{page-1}"))
    
    if end_idx < len(products):
        nav_buttons.append(InlineKeyboardButton(text="Keyingi ▶️", callback_data=f"product_page_{session_id}_{firm_id}_{category_id}_{page+1}"))
    
    if nav_buttons:
        keyboard.append(nav_buttons)
    
    keyboard.append([InlineKeyboardButton(text="🔍 Qidiruv", callback_data=f"category_search_{session_id}_{firm_id}")])
    keyboard.append([InlineKeyboardButton(text="⬅️ Ortga", callback_data=f"firm_select_{session_id}_{firm_id}")])
    
    await callback.message.answer(
        f"📄 Sahifa {page + 1}:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=keyboard)
    )
    
    await callback.answer()


# ==================== MAHSULOT XABARINI YUBORISH ====================

async def send_product_message(bot, chat_id: int, product: dict, session_id: int, firm_id: int, index: int = None):
    """
    Mahsulot xabarini yuborish (rasm va ma'lumotlar bilan)
    """
    product_name = product.get('name', 'Nomalum')
    firm_name = product.get('firm_name', 'Nomalum')
    
    # Narx ma'lumotlari
    price = product.get('price', 0)
    cheapest_price = product.get('cheapest_price', price)
    
    # Matn tayyorlash
    text = f"📦 <b>{product_name}</b>\n"
    
    if index:
        text = f"{index}. " + text
    
    text += f"🏢 {firm_name}\n"
    text += f"💰 Eng arzon: ${format_price(cheapest_price)}\n"
    
    # Klaviatura
    keyboard = get_product_item_keyboard(product['id'], session_id)
    
    # Rasm bilan yuborish
    photo_path = product.get('photo_path')
    if photo_path:
        photo_path = clean_photo_path(photo_path)
    
    if photo_path and os.path.exists(photo_path):
        try:
            photo = FSInputFile(photo_path)
            await bot.send_photo(
                chat_id=chat_id,
                photo=photo,
                caption=text,
                reply_markup=keyboard,
                parse_mode="HTML"
            )
            return
        except Exception as e:
            logger.error(f"Rasm yuborishda xato: {e}")
    
    # Faqat matn
    await bot.send_message(
        chat_id=chat_id,
        text=text,
        reply_markup=keyboard,
        parse_mode="HTML"
    )


# ==================== MAHSULOT NARXINI KO'RISH ====================

@product_router.callback_query(F.data.startswith("item_price_"))
async def show_item_price(callback: CallbackQuery):
    """
    Mahsulot narxlarini ko'rsatish
    """
    product_id = int(callback.data.split("_")[-1])
    
    # Database dan mahsulotni olish
    from database import db
    product = await db.get_product(product_id)
    
    if not product:
        await callback.answer("❌ Mahsulot topilmadi!", show_alert=True)
        return
    
    text = (
        f"💰 <b>NARX MA'LUMOTLARI</b>\n\n"
        f"📦 {product['name']}\n"
        f"🏢 {product['firm_name']}\n\n"
        f"💵 Joriy narx: ${format_price(product['price'])}\n"
        f"📊 Avvalgi narx: ${format_price(product['previous_price'])}\n"
        f"💰 Eng arzon: ${format_price(product['cheapest_price'])}\n"
    )
    
    await callback.answer(text, show_alert=True)


# ==================== MAHSULOT INFO ====================

@product_router.callback_query(F.data.startswith("item_info_"))
async def show_item_info(callback: CallbackQuery):
    """
    Mahsulot to'liq ma'lumotlari
    """
    product_id = int(callback.data.split("_")[-1])
    
    # Database dan mahsulotni olish
    from database import db
    product = await db.get_product(product_id)
    
    if not product:
        await callback.answer("❌ Mahsulot topilmadi!", show_alert=True)
        return
    
    text = (
        f"ℹ️ <b>MAHSULOT MA'LUMOTLARI</b>\n\n"
        f"📦 <b>Nomi:</b> {product['name']}\n"
        f"🏢 <b>Firma:</b> {product['firm_name']}\n"
        f"📂 <b>Kategoriya:</b> {product['category_name']}\n\n"
        f"💰 <b>Eng arzon:</b> ${format_price(product['cheapest_price'])}\n"
        f"📊 <b>Avvalgi narx:</b> ${format_price(product['previous_price'])}\n"
        f"💵 <b>Joriy narx:</b> ${format_price(product['price'])}\n\n"
    )
    
    if product.get('description'):
        text += f"📝 <b>Tavsif:</b> {product['description']}\n"
    
    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔙 Ortga", callback_data=f"back_to_item_{item_id}")]
    ])
    
    # Rasmli xabar yoki matnli xabarni tekshirish
    if callback.message.photo:
        await callback.message.edit_caption(
            caption=text,
            reply_markup=keyboard,
            parse_mode="HTML"
        )
    else:
        await callback.message.edit_text(
            text,
            reply_markup=keyboard,
            parse_mode="HTML"
        )
    
    await callback.answer()


@product_router.callback_query(F.data.startswith("back_to_item_"))
async def back_to_item(callback: CallbackQuery, state: FSMContext):
    """
    Mahsulot xabariga qaytish
    """
    item_id = int(callback.data.split("_")[-1])
    
    data = await state.get_data()
    session_id = data.get('session_id')
    
    # TODO: Database dan mahsulotni olish
    product = {
        'name': 'Samsung Galaxy A54',
        'firm_name': 'ALIF SHOP',
        'cheapest_price': 245.0
    }
    
    text = f"📦 <b>{product['name']}</b>\n"
    text += f"🏢 {product['firm_name']}\n"
    text += f"💰 Eng arzon: ${format_price(product['cheapest_price'])}\n"
    
    keyboard = get_product_item_keyboard(item_id, session_id)
    
    # Rasmli xabar yoki matnli xabarni tekshirish
    if callback.message.photo:
        await callback.message.edit_caption(
            caption=text,
            reply_markup=keyboard,
            parse_mode="HTML"
        )
    else:
        await callback.message.edit_text(
            text,
            reply_markup=keyboard,
            parse_mode="HTML"
        )
    
    await callback.answer()


# ==================== MAHSULOT QIDIRISH ====================

@product_router.callback_query(F.data.startswith("category_search_"))
async def search_in_category_start(callback: CallbackQuery, state: FSMContext):
    """
    Kategoriya ichida qidirish
    """
    parts = callback.data.split("_")
    session_id = int(parts[2])
    firm_id = int(parts[3])
    
    await state.update_data(
        session_id=session_id,
        current_firm_id=firm_id,
        search_mode='category'
    )
    await state.set_state(PurchaseStates.searching)
    
    text = (
        "🔍 <b>MAHSULOT QIDIRUV</b>\n\n"
        "Mahsulot nomini kiriting:\n"
        "Kamida 2 ta harf\n\n"
        "Misol: <code>samsung</code>, <code>iphone</code>\n\n"
        "❌ Bekor qilish: /cancel"
    )
    
    await callback.message.edit_text(text, parse_mode="HTML")
    await callback.answer()


@product_router.message(PurchaseStates.searching, F.text)
async def process_product_search(message: Message, state: FSMContext):
    """
    Mahsulot qidiruvni qayta ishlash
    """
    search_query = message.text.strip().lower()
    data = await state.get_data()
    
    if len(search_query) < 2:
        await message.answer("❌ Kamida 2 ta harf kiriting!")
        return
    
    # TODO: Database dan qidirish (fuzzy search)
    # products = await db.get_products()
    # matches = []
    # for product in products:
    #     ratio = fuzz.ratio(search_query, product['name'].lower())
    #     partial_ratio = fuzz.partial_ratio(search_query, product['name'].lower())
    #     max_ratio = max(ratio, partial_ratio)
    #     if max_ratio > 60:
    #         matches.append((product, max_ratio))
    # matches.sort(key=lambda x: x[1], reverse=True)
    
    # Placeholder
    matches = [
        ({'id': 1, 'name': 'Samsung Galaxy A54', 'price': 250.0, 'cheapest_price': 245.0}, 85),
        ({'id': 2, 'name': 'Samsung Galaxy S24', 'price': 800.0, 'cheapest_price': 780.0}, 75)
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
    
    session_id = data.get('session_id')
    
    for product, ratio in matches[:10]:  # Top 10
        keyboard.append([
            InlineKeyboardButton(
                text=f"📦 {product['name']} ({ratio}%) - ${format_price(product['cheapest_price'])}",
                callback_data=f"search_select_{product['id']}"
            )
        ])
    
    keyboard.append([InlineKeyboardButton(text="🔍 Yangi qidiruv", callback_data=f"category_search_{session_id}_{data.get('current_firm_id')}")])
    keyboard.append([InlineKeyboardButton(text="⬅️ Ortga", callback_data=f"firm_select_{session_id}_{data.get('current_firm_id')}")])
    
    text = (
        f"🔍 <b>QIDIRUV NATIJALARI</b>\n\n"
        f"'{search_query}' uchun topildi: {len(matches)} ta\n\n"
        f"Mahsulotni tanlang:"
    )
    
    await message.answer(
        text,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=keyboard),
        parse_mode="HTML"
    )
    
    await state.set_state(PurchaseStates.selecting_product)


@product_router.callback_query(F.data.startswith("search_select_"))
async def select_from_search(callback: CallbackQuery, state: FSMContext):
    """
    Qidiruv natijasidan mahsulot tanlash
    """
    product_id = int(callback.data.split("_")[-1])
    
    # Mahsulot ma'lumotlarini ko'rsatish va miqdor so'rash
    # Bu yerda add_to_cart logikasiga o'tadi
    await callback.answer("✅ Mahsulot tanlandi!")
    
    # TODO: Miqdor so'rash
    # await ask_quantity(callback, state, product_id)


# ==================== MIQDOR TANLASH ====================

@product_router.callback_query(F.data.startswith("item_edit_qty_"))
async def edit_item_quantity(callback: CallbackQuery, state: FSMContext):
    """
    Mahsulot miqdorini o'zgartirish
    """
    item_id = int(callback.data.split("_")[-1])
    
    await state.update_data(editing_item_id=item_id)
    await state.set_state(PurchaseStates.editing_item)
    
    # TODO: Database dan itemni olish
    item = {'product_name': 'Samsung Galaxy A54', 'quantity': 10}
    
    text = (
        f"✏️ <b>MIQDORNI O'ZGARTIRISH</b>\n\n"
        f"📦 {item['product_name']}\n"
        f"📊 Hozirgi miqdor: {item['quantity']} ta\n\n"
        f"Yangi miqdorni tanlang:"
    )
    
    # Rasmli xabar yoki matnli xabarni tekshirish
    if callback.message.photo:
        await callback.message.edit_caption(
            caption=text,
            reply_markup=get_quantity_keyboard(item_id),
            parse_mode="HTML"
        )
    else:
        await callback.message.edit_text(
            text,
            reply_markup=get_quantity_keyboard(item_id),
            parse_mode="HTML"
        )
    
    await callback.answer()


@product_router.callback_query(F.data.startswith("qty_"))
async def select_quantity(callback: CallbackQuery, state: FSMContext):
    """
    Miqdor tanlash
    """
    parts = callback.data.split("_")
    item_id = int(parts[1])
    qty_value = parts[2]
    
    if qty_value == "custom":
        # Qo'lda kiritish
        await state.set_state(PurchaseStates.entering_quantity_manual)
        
        text = (
            "✏️ <b>MIQDORNI KIRITING</b>\n\n"
            "Butun son kiriting:\n"
            "Misol: <code>35</code>, <code>150</code>\n\n"
            "❌ Bekor qilish: /cancel"
        )
        
        await callback.message.edit_text(text, parse_mode="HTML")
        await callback.answer()
        return
    
    # Tayyor miqdor
    quantity = int(qty_value)
    
    # TODO: Database da miqdorni yangilash
    # await db.update_item_quantity(item_id, quantity)
    
    logger.info(f"✏️ Item {item_id} miqdori yangilandi: {quantity}")
    
    data = await state.get_data()
    session_id = data.get('session_id')
    
    await callback.message.edit_text(
        f"✅ Miqdor yangilandi: <b>{quantity} ta</b>",
        parse_mode="HTML"
    )
    
    await callback.answer("✅ Miqdor yangilandi!")


@product_router.message(PurchaseStates.entering_quantity_manual)
async def process_custom_quantity(message: Message, state: FSMContext):
    """
    Qo'lda kiritilgan miqdorni qayta ishlash
    """
    try:
        quantity = int(message.text.strip())
        
        if quantity <= 0:
            await message.answer("❌ Miqdor 0 dan katta bo'lishi kerak!")
            return
        
        if quantity > 100000:
            await message.answer("❌ Miqdor juda katta (max: 100,000)!")
            return
        
        data = await state.get_data()
        item_id = data.get('editing_item_id')
        
        # TODO: Database da yangilash
        # await db.update_item_quantity(item_id, quantity)
        
        logger.info(f"✏️ Item {item_id} miqdori yangilandi: {quantity}")
        
        # Xabarni o'chirish
        try:
            await message.delete()
        except:
            pass
        
        await message.answer(
            f"✅ Miqdor yangilandi: <b>{quantity} ta</b>",
            parse_mode="HTML"
        )
        
        await state.set_state(PurchaseStates.confirming_in_firm)
        
    except ValueError:
        await message.answer("❌ Faqat butun son kiriting!")


# ==================== BEKOR QILISH ====================

@product_router.callback_query(F.data.startswith("item_cancel_"))
async def cancel_item_action(callback: CallbackQuery, state: FSMContext):
    """
    Amalni bekor qilish
    """
    await callback.message.edit_text("❌ Bekor qilindi")
    await callback.answer()
    
    await state.set_state(PurchaseStates.confirming_in_firm)