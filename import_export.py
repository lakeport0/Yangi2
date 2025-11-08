"""
Admin - Excel import va ZIP rasm import
"""
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, Document
from aiogram.fsm.context import FSMContext
import os
import zipfile
import shutil
from pathlib import Path

from database import db
from config import logger, ADMIN_IDS
from keyboards.admin_menu import get_product_management_keyboard
from states import AdminStates

router = Router(name="admin_import")


# ==================== EXCEL IMPORT ====================

@router.callback_query(F.data == "admin_product_import")
async def product_import_start(callback: CallbackQuery, state: FSMContext):
    """Excel import boshlash"""
    await state.set_state(AdminStates.import_excel)
    
    text = (
        "📤 <b>EXCEL IMPORT</b>\n\n"
        "Excel faylni yuboring:\n\n"
        "<b>Format:</b>\n"
        "• Nomi | Kategoriya | Firma | Narx | Tasvir\n\n"
        "<b>Misol:</b>\n"
        "• Cola 0.5L | Ichimliklar | Firma1 | 1.50 | Gazlangan ichimlik\n\n"
        "❌ Bekor qilish: /cancel"
    )
    
    await callback.message.edit_text(text, parse_mode="HTML")
    await callback.answer()


@router.message(AdminStates.import_excel, F.document)
async def process_excel_import(message: Message, state: FSMContext):
    """Excel faylni qayta ishlash"""
    document: Document = message.document
    
    # Fayl turini tekshirish
    if not document.file_name.endswith(('.xlsx', '.xls')):
        await message.answer("❌ Faqat Excel fayl (.xlsx, .xls) yuboring!")
        return
    
    await message.answer("⏳ Fayl yuklanmoqda va qayta ishlanmoqda...")
    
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
        df = pd.read_excel(file_path)
        
        # Ustun nomlarini tekshirish
        required_columns = ['Nomi', 'Kategoriya', 'Firma', 'Narx']
        missing_columns = [col for col in required_columns if col not in df.columns]
        
        if missing_columns:
            await message.answer(
                f"❌ Kerakli ustunlar topilmadi: {', '.join(missing_columns)}\n\n"
                f"Kerakli ustunlar: Nomi, Kategoriya, Firma, Narx"
            )
            os.remove(file_path)
            return
        
        # Import qilish
        success_count = 0
        error_count = 0
        errors = []
        
        for index, row in df.iterrows():
            try:
                name = str(row['Nomi']).strip()
                category_name = str(row['Kategoriya']).strip() if pd.notna(row['Kategoriya']) else None
                firm_name = str(row['Firma']).strip() if pd.notna(row['Firma']) else None
                price = float(row['Narx']) if pd.notna(row['Narx']) else 0
                description = str(row.get('Tasvir', '')).strip() if pd.notna(row.get('Tasvir')) else None
                
                # Kategoriya topish yoki yaratish
                category_id = None
                if category_name and category_name.lower() != 'nan':
                    categories = await db.get_categories()
                    category = next((c for c in categories if c['name'].lower() == category_name.lower()), None)
                    
                    if not category:
                        category_id = await db.create_category(category_name)
                    else:
                        category_id = category['id']
                
                # Firma topish yoki yaratish
                firm_id = None
                if firm_name and firm_name.lower() != 'nan':
                    firms = await db.get_firms()
                    firm = next((f for f in firms if f['name'].lower() == firm_name.lower()), None)
                    
                    if not firm:
                        firm_id = await db.create_firm(firm_name)
                    else:
                        firm_id = firm['id']
                
                # Mahsulot yaratish
                product_id = await db.create_product(
                    name=name,
                    category_id=category_id,
                    firm_id=firm_id,
                    price=price,
                    description=description
                )
                
                if product_id:
                    success_count += 1
                else:
                    error_count += 1
                    errors.append(f"Qator {index + 2}: {name}")
                    
            except Exception as e:
                error_count += 1
                errors.append(f"Qator {index + 2}: {str(e)}")
                logger.error(f"Import xatosi qator {index + 2}: {e}")
        
        # Faylni o'chirish
        os.remove(file_path)
        
        # Natija
        result_text = (
            f"✅ <b>IMPORT YAKUNLANDI</b>\n\n"
            f"✅ Muvaffaqiyatli: {success_count} ta\n"
            f"❌ Xatolar: {error_count} ta\n"
        )
        
        if errors and len(errors) <= 10:
            result_text += f"\n<b>Xatolar:</b>\n" + "\n".join(errors[:10])
        elif errors:
            result_text += f"\n<b>Birinchi 10 xato:</b>\n" + "\n".join(errors[:10])
        
        await state.clear()
        
        await message.answer(
            result_text,
            reply_markup=get_product_management_keyboard(),
            parse_mode="HTML"
        )
        
    except Exception as e:
        logger.error(f"Excel import xatosi: {e}")
        await message.answer(
            f"❌ Xatolik yuz berdi: {str(e)}\n\n"
            f"Iltimos, fayl formatini tekshiring.",
            reply_markup=get_product_management_keyboard()
        )
        
        # Faylni o'chirish
        if os.path.exists(file_path):
            os.remove(file_path)
        
        await state.clear()


# ==================== ZIP RASM IMPORT ====================

@router.callback_query(F.data == "admin_photo_import")
async def photo_import_start(callback: CallbackQuery, state: FSMContext):
    """ZIP rasm import boshlash"""
    await state.set_state(AdminStates.import_photos)
    
    text = (
        "📷 <b>ZIP RASM IMPORT</b>\n\n"
        "ZIP arxivni yuboring:\n\n"
        "<b>Format:</b>\n"
        "• Rasm nomi = Mahsulot ID yoki nomi\n"
        "• Misol: 123.jpg yoki cola.png\n\n"
        "<b>Qo'llab-quvvatlanadigan formatlar:</b>\n"
        "• .jpg, .jpeg, .png, .webp\n\n"
        "❌ Bekor qilish: /cancel"
    )
    
    await callback.message.edit_text(text, parse_mode="HTML")
    await callback.answer()


@router.message(AdminStates.import_photos, F.document)
async def process_zip_import(message: Message, state: FSMContext):
    """ZIP faylni qayta ishlash"""
    document: Document = message.document
    
    # Fayl turini tekshirish
    if not document.file_name.endswith('.zip'):
        await message.answer("❌ Faqat ZIP arxiv yuboring!")
        return
    
    await message.answer("⏳ Arxiv yuklanmoqda va rasmlar qayta ishlanmoqda...")
    
    try:
        # Faylni yuklab olish
        file = await message.bot.get_file(document.file_id)
        zip_path = f"data/temp_{document.file_name}"
        extract_path = "data/temp_photos"
        
        # Papkalar yaratish
        os.makedirs("data", exist_ok=True)
        os.makedirs("data/photos", exist_ok=True)
        
        # ZIP faylni saqlash
        await message.bot.download_file(file.file_path, zip_path)
        
        # Arxivni ochish
        with zipfile.ZipFile(zip_path, 'r') as zip_ref:
            zip_ref.extractall(extract_path)
        
        # Rasmlarni qayta ishlash
        success_count = 0
        error_count = 0
        errors = []
        
        supported_formats = ('.jpg', '.jpeg', '.png', '.webp')
        
        for root, dirs, files in os.walk(extract_path):
            for filename in files:
                if not filename.lower().endswith(supported_formats):
                    continue
                
                try:
                    file_path = os.path.join(root, filename)
                    file_base = os.path.splitext(filename)[0]
                    
                    # Mahsulot topish (ID bo'yicha yoki nom bo'yicha)
                    product = None
                    
                    # Avval ID bo'yicha
                    if file_base.isdigit():
                        product = await db.get_product(int(file_base))
                    
                    # Agar topilmasa, nom bo'yicha
                    if not product:
                        products = await db.get_all_products()
                        product = next(
                            (p for p in products if p['name'].lower() == file_base.lower()),
                            None
                        )
                    
                    if not product:
                        error_count += 1
                        errors.append(f"{filename}: Mahsulot topilmadi")
                        continue
                    
                    # Rasmni ko'chirish
                    new_filename = f"{product['id']}{os.path.splitext(filename)[1]}"
                    new_path = os.path.join("data/photos", new_filename)
                    
                    shutil.copy2(file_path, new_path)
                    
                    # Database yangilash
                    success = await db.update_product_photo(
                        product['id'],
                        f"photos/{new_filename}"
                    )
                    
                    if success:
                        success_count += 1
                    else:
                        error_count += 1
                        errors.append(f"{filename}: Database xatosi")
                        
                except Exception as e:
                    error_count += 1
                    errors.append(f"{filename}: {str(e)}")
                    logger.error(f"Rasm import xatosi {filename}: {e}")
        
        # Vaqtinchalik fayllarni o'chirish
        os.remove(zip_path)
        shutil.rmtree(extract_path)
        
        # Natija
        result_text = (
            f"✅ <b>RASM IMPORT YAKUNLANDI</b>\n\n"
            f"✅ Muvaffaqiyatli: {success_count} ta\n"
            f"❌ Xatolar: {error_count} ta\n"
        )
        
        if errors and len(errors) <= 10:
            result_text += f"\n<b>Xatolar:</b>\n" + "\n".join(errors[:10])
        elif errors:
            result_text += f"\n<b>Birinchi 10 xato:</b>\n" + "\n".join(errors[:10])
        
        await state.clear()
        
        await message.answer(
            result_text,
            reply_markup=get_product_management_keyboard(),
            parse_mode="HTML"
        )
        
    except Exception as e:
        logger.error(f"ZIP import xatosi: {e}")
        await message.answer(
            f"❌ Xatolik yuz berdi: {str(e)}",
            reply_markup=get_product_management_keyboard()
        )
        
        # Vaqtinchalik fayllarni o'chirish
        if os.path.exists(zip_path):
            os.remove(zip_path)
        if os.path.exists(extract_path):
            shutil.rmtree(extract_path)
        
        await state.clear()


# ==================== EXCEL EXPORT ====================

@router.callback_query(F.data == "admin_product_export")
async def product_export(callback: CallbackQuery):
    """Mahsulotlarni Excel ga export qilish"""
    await callback.answer("⏳ Export qilinmoqda...", show_alert=False)
    
    try:
        products = await db.get_all_products()
        
        if not products:
            await callback.answer("❌ Mahsulotlar yo'q!", show_alert=True)
            return
        
        # DataFrame yaratish
        import pandas as pd
        
        data = []
        for p in products:
            data.append({
                'ID': p['id'],
                'Nomi': p['name'],
                'Kategoriya': p.get('category_name', ''),
                'Firma': p.get('firm_name', ''),
                'Narx': p.get('price', 0),
                'Tasvir': p.get('description', ''),
                'Rasm': '✅' if p.get('photo_path') else '❌'
            })
        
        df = pd.DataFrame(data)
        
        # Faylni saqlash
        os.makedirs("data", exist_ok=True)
        file_path = "data/products_export.xlsx"
        df.to_excel(file_path, index=False)
        
        # Faylni yuborish
        from aiogram.types import FSInputFile
        file = FSInputFile(file_path)
        
        await callback.message.answer_document(
            file,
            caption=f"📥 <b>MAHSULOTLAR EXPORT</b>\n\n{len(products)} ta mahsulot",
            parse_mode="HTML"
        )
        
        # Faylni o'chirish
        os.remove(file_path)
        
        await callback.answer()
        
    except Exception as e:
        logger.error(f"Export xatosi: {e}")
        await callback.answer("❌ Export xatosi!", show_alert=True)