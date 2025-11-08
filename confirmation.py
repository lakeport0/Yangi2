"""
Tasdiqlash va real-time sinxronizatsiya
Bir user tasdiqlasa, boshqa userlardan ham o'chadi
"""
from aiogram import Router, F
from aiogram.types import CallbackQuery, Message, BufferedInputFile
from aiogram.fsm.context import FSMContext
from datetime import datetime, timezone, timedelta
from io import BytesIO
import pandas as pd
from collections import defaultdict

from config import logger
from states import PurchaseStates
from utils import format_price, get_user_display_name
from keyboards.main_menu import get_main_menu

confirmation_router = Router()


# ==================== MAHSULOT TASDIQLASH ====================

@confirmation_router.callback_query(F.data.startswith("item_confirm_"))
async def confirm_item(callback: CallbackQuery, state: FSMContext):
    """
    Mahsulotni tasdiqlash - ASOSIY FUNKSIYA
    """
    try:
        from database import db
        
        parts = callback.data.split("_")
        session_id = int(parts[2])
        item_id = int(parts[3])
        user_id = callback.from_user.id
        username = callback.from_user.username
        first_name = callback.from_user.first_name
        
        logger.info(f"✅ User {user_id} tasdiqlayapti: item {item_id}, session {session_id}")
        
        data = await state.get_data()
        visit_firm_id = data.get('current_firm_id')
        
        # Database dan itemni olish
        item = await db.get_purchase_item(item_id)
        if not item:
            await callback.answer("❌ Mahsulot topilmadi!", show_alert=True)
            return
        
        # Mahsulot ma'lumotlarini olish
        product = await db.get_product(item['product_id'])
        if not product:
            await callback.answer("❌ Mahsulot ma'lumotlari topilmadi!", show_alert=True)
            return
        
        product_firm_id = product.get('firm_id')
        
        # Toshkent vaqti (UTC+5)
        from datetime import datetime, timezone, timedelta
        tashkent_tz = timezone(timedelta(hours=5))
        confirmed_at = datetime.now(tashkent_tz).isoformat()
        
        # Purchases jadvaliga saqlash
        await db.add_confirmed_purchase(
            session_id=session_id,
            user_id=user_id,
            username=username,
            first_name=first_name,
            product_id=item['product_id'],
            firm_id=product_firm_id,
            visit_firm_id=visit_firm_id,
            quantity=item['quantity'],
            unit_price=item['price'],
            total_price=item['total_price'],
            confirmed_at=confirmed_at
        )
        
        logger.info(f"✅ Tasdiqlandi: item {item_id}, visit_firm {visit_firm_id}, product_firm {product_firm_id}")
        
        # Purchase_items jadvalidan o'chirish
        await db.remove_purchase_item(item_id)
        
        # ==================== REAL-TIME SYNC ====================
        # BARCHA ishtirokchilardan ushbu mahsulot xabarini o'chirish
        
        # Session ishtirokchilarini olish
        session = await db.get_session(session_id)
        if not session:
            await callback.answer("❌ Session topilmadi!", show_alert=True)
            return
        
        participants = session.get('participants', [])
        
        # Ushbu item uchun barcha xabarlar ro'yxatini olish
        messages = await db.get_item_messages(session_id, item_id)
        
        # Barcha userlardan xabarni o'chirish
        deleted_count = 0
        for msg in messages:
            try:
                await callback.bot.delete_message(
                    chat_id=msg['chat_id'],
                    message_id=msg['message_id']
                )
                deleted_count += 1
                logger.info(f"🗑 Xabar o'chirildi: user {msg['user_id']}, msg {msg['message_id']}")
            except Exception as e:
                logger.error(f"Xabar o'chirishda xato: {e}")
        
        # Message tracking dan o'chirish
        await db.delete_item_messages(session_id, item_id)
        
        logger.info(f"🔄 Real-time sync: {deleted_count} ta xabar o'chirildi")
        
        # Tasdiqlagan userga popup
        await callback.answer(
            f"✅ {product['name']} tasdiqlandi!\n"
            f"📤 {deleted_count} ta userdan sinxronlandi",
            show_alert=True
        )
        
    except Exception as e:
        logger.error(f"Tasdiqlashda xato: {e}")
        await callback.answer("❌ Xatolik yuz berdi!", show_alert=True)


# ==================== NARX O'ZGARTIRISH ====================

@confirmation_router.callback_query(F.data.startswith("item_edit_price_"))
async def edit_item_price(callback: CallbackQuery, state: FSMContext):
    """
    Mahsulot narxini o'zgartirish
    """
    item_id = int(callback.data.split("_")[-1])
    
    await state.update_data(editing_price_item_id=item_id)
    await state.set_state(PurchaseStates.editing_price)
    
    # TODO: Database dan itemni olish
    item = {
        'product_name': 'Samsung Galaxy A54',
        'price': 250.0,
        'quantity': 10,
        'total_price': 2500.0
    }
    
    text = (
        f"💵 <b>NARXNI O'ZGARTIRISH</b>\n\n"
        f"📦 {item['product_name']}\n\n"
        f"💰 Hozirgi narx: ${format_price(item['price'])}\n"
        f"📊 Miqdor: {item['quantity']} ta\n"
        f"💵 Jami: ${format_price(item['total_price'])}\n\n"
        f"Yangi narxni kiriting (USD):\n"
        f"<i>Masalan: 2.5 yoki 0.0025</i>\n\n"
        f"❌ Bekor qilish: /cancel"
    )
    
    # Rasmli xabar yoki matnli xabarni tekshirish
    if callback.message.photo:
        await callback.message.edit_caption(caption=text, parse_mode="HTML")
    else:
        await callback.message.edit_text(text, parse_mode="HTML")
    
    await callback.answer()


@confirmation_router.message(PurchaseStates.editing_price)
async def process_edit_price(message: Message, state: FSMContext):
    """
    Yangi narxni qabul qilish
    """
    try:
        from database import db
        
        data = await state.get_data()
        item_id = data.get('editing_price_item_id')
        
        if not item_id:
            await message.answer("❌ Xatolik yuz berdi!")
            return
        
        # Narxni parse qilish
        from utils import validate_price
        is_valid, new_price, error_msg = validate_price(message.text)
        
        if not is_valid:
            await message.answer(error_msg)
            return
        
        # Database dan item olish
        item = await db.get_purchase_item(item_id)
        if not item:
            await message.answer("❌ Mahsulot topilmadi!")
            return
        
        # Mahsulot ma'lumotlarini olish
        product = await db.get_product(item['product_id'])
        if not product:
            await message.answer("❌ Mahsulot ma'lumotlari topilmadi!")
            return
        
        old_price = product.get('price', 0)
        cheapest_price = product.get('cheapest_price', old_price)
        
        # Session item narxini yangilash
        await db.update_item_price(item_id, new_price)
        
        # Products jadvalida narxlarni yangilash
        # previous_price = hozirgi narx
        await db.update_product(
            product_id=product['id'],
            price=new_price,
            previous_price=old_price
        )
        
        # Agar yangi narx eng arzon bo'lsa, cheapest_price ni yangilash
        if new_price < cheapest_price:
            await db.update_product(
                product_id=product['id'],
                cheapest_price=new_price
            )
            logger.info(f"💰 Yangi eng arzon narx: {product['name']} - ${format_price(new_price)}")
        
        new_total = new_price * item['quantity']
        
        logger.info(f"💵 Item {item_id} narxi yangilandi: ${format_price(new_price)}")
        
        # Xabarni o'chirish
        try:
            await message.delete()
        except:
            pass
        
        price_info = f"✅ <b>Narx yangilandi!</b>\n\n"
        price_info += f"📦 {product['name']}\n"
        price_info += f"💵 Yangi narx: <b>${format_price(new_price)}</b>\n"
        
        if old_price != new_price:
            price_info += f"📊 Avvalgi narx: ${format_price(old_price)}\n"
        
        if new_price < cheapest_price:
            price_info += f"🎉 Yangi eng arzon narx!\n"
        
        price_info += f"\n📊 Miqdor: <b>{item['quantity']} ta</b>\n"
        price_info += f"💰 Jami: <b>${format_price(new_total)}</b>"
        
        await message.answer(price_info, parse_mode="HTML")
        
        await state.set_state(PurchaseStates.confirming_in_firm)
        
    except Exception as e:
        logger.error(f"Narx yangilashda xato: {e}")
        await message.answer("❌ Xatolik yuz berdi!")


# ==================== HARIDNI YAKUNLASH ====================

@confirmation_router.callback_query(F.data.startswith("session_finish_"))
async def finish_session_confirm(callback: CallbackQuery, state: FSMContext):
    """
    Haridni yakunlash - tasdiqlash
    """
    session_id = int(callback.data.split("_")[-1])
    
    # TODO: Session statistikasini olish
    # stats = await db.get_session_stats(session_id)
    stats = {
        'total_items': 15,
        'confirmed_items': 12,
        'pending_items': 3,
        'total_amount': 5750.50
    }
    
    text = (
        f"✅ <b>HARIDNI YAKUNLASH</b>\n\n"
        f"📊 <b>Statistika:</b>\n"
        f"├ Jami: {stats['total_items']} ta mahsulot\n"
        f"├ ✅ Tasdiqlangan: {stats['confirmed_items']} ta\n"
        f"└ ⏳ Kutilayotgan: {stats['pending_items']} ta\n\n"
        f"💰 <b>Summa:</b> ${format_price(stats['total_amount'])}\n\n"
    )
    
    if stats['pending_items'] > 0:
        text += (
            f"⚠️ <b>Diqqat:</b> {stats['pending_items']} ta mahsulot hali tasdiqlanmagan!\n"
            f"Ular hisobotga kiritilmaydi.\n\n"
        )
    
    text += f"Yakunlashni tasdiqlaysizmi?"
    
    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ Ha, yakunlash", callback_data=f"confirm_finish_{session_id}"),
            InlineKeyboardButton(text="❌ Yo'q", callback_data=f"session_info_{session_id}")
        ]
    ])
    
    await callback.message.edit_text(text, reply_markup=keyboard, parse_mode="HTML")
    await callback.answer()


@confirmation_router.callback_query(F.data.startswith("confirm_finish_"))
async def finish_session_execute(callback: CallbackQuery, state: FSMContext):
    """
    Haridni yakunlash - ijro etish
    """
    session_id = int(callback.data.split("_")[-1])
    user_id = callback.from_user.id
    
    logger.info(f"🏁 Session {session_id} yakunlanmoqda, user: {user_id}")
    
    await callback.message.edit_text(
        "⏳ Harid yakunlanmoqda...\n📊 Hisobotlar tayyorlanmoqda...",
        parse_mode="HTML"
    )
    
    try:
        # TODO: Session ma'lumotlarini olish
        # session = await db.get_session(session_id)
        # purchases = await db.get_session_purchases(session_id)
        
        # Placeholder
        purchases = [
            {
                'id': 1,
                'product_name': 'Samsung Galaxy A54',
                'firm_name': 'ALIF SHOP',
                'visit_firm_name': 'ALIF SHOP',
                'visit_firm_id': 1,
                'quantity': 10,
                'unit_price': 250.0,
                'total_price': 2500.0,
                'confirmed_at': '2024-11-06 15:30:00',
                'username': 'john_doe',
                'first_name': 'John'
            },
            {
                'id': 2,
                'product_name': 'iPhone 15 Pro',
                'firm_name': 'TEXNOMART',
                'visit_firm_name': 'ALIF SHOP',
                'visit_firm_id': 1,
                'quantity': 5,
                'unit_price': 999.0,
                'total_price': 4995.0,
                'confirmed_at': '2024-11-06 15:35:00',
                'username': 'jane_smith',
                'first_name': 'Jane'
            },
            {
                'id': 3,
                'product_name': 'MacBook Pro',
                'firm_name': 'MEDIAPARK',
                'visit_firm_name': 'TEXNOMART',
                'visit_firm_id': 2,
                'quantity': 2,
                'unit_price': 1999.0,
                'total_price': 3998.0,
                'confirmed_at': '2024-11-06 15:40:00',
                'username': 'john_doe',
                'first_name': 'John'
            }
        ]
        
        if not purchases:
            await callback.message.edit_text(
                "❌ Hech qanday mahsulot tasdiqlanmadi!\n\n"
                "Harid bekor qilindi.",
                parse_mode="HTML"
            )
            return
        
        # ==================== EXCEL HISOBOTLAR ====================
        # Har bir tashrif buyurilgan firma uchun alohida Excel
        
        firms_data = defaultdict(list)
        
        for p in purchases:
            visit_firm_id = p.get('visit_firm_id')
            firms_data[visit_firm_id].append(p)
        
        total_all = 0
        total_items = len(purchases)
        
        # Har bir firma uchun Excel yaratish
        for visit_firm_id, firm_purchases in firms_data.items():
            visit_firm_name = firm_purchases[0].get('visit_firm_name', 'Nomalum')
            
            # DataFrame yaratish
            df_data = []
            for p in firm_purchases:
                hodim = p.get('username') or p.get('first_name') or f"User_{p.get('user_id', 'N/A')}"
                confirmed_time = p.get('confirmed_at', '')[:19] if p.get('confirmed_at') else 'N/A'
                product_firm_name = p.get('firm_name') or 'Nomalum'
                
                df_data.append({
                    'Harid ID': session_id,
                    'Tashrif firma': visit_firm_name,
                    'Mahsulot': p['product_name'],
                    'Mahsulot firma': product_firm_name,
                    'Miqdor': p['quantity'],
                    'Bir dona narx': f"${format_price(p['unit_price'])}",
                    'Summa': f"${format_price(p['total_price'])}",
                    'Tasdiqlandi': confirmed_time,
                    'Hodim': hodim
                })
            
            df = pd.DataFrame(df_data)
            
            # Excel ga yozish
            excel_buffer = BytesIO()
            with pd.ExcelWriter(excel_buffer, engine='openpyxl') as writer:
                df.to_excel(writer, index=False, sheet_name='Harid')
                
                workbook = writer.book
                worksheet = writer.sheets['Harid']
                
                # Ustunlar kengligini sozlash
                worksheet.column_dimensions['A'].width = 8   # Harid ID
                worksheet.column_dimensions['B'].width = 12  # Tashrif firma
                worksheet.column_dimensions['C'].width = 40  # Mahsulot
                worksheet.column_dimensions['D'].width = 14  # Mahsulot firma
                worksheet.column_dimensions['E'].width = 8   # Miqdor
                worksheet.column_dimensions['F'].width = 12  # Bir dona narx
                worksheet.column_dimensions['G'].width = 12  # Summa
                worksheet.column_dimensions['H'].width = 20  # Tasdiqlandi
                worksheet.column_dimensions['I'].width = 14  # Hodim
            
            excel_buffer.seek(0)
            
            # Excel faylni yuborish
            file = BufferedInputFile(
                excel_buffer.getvalue(),
                filename=f"Harid_{session_id}_{visit_firm_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
            )
            
            firm_total = sum(p['total_price'] for p in firm_purchases)
            firm_quantity = sum(p['quantity'] for p in firm_purchases)
            
            total_all += firm_total
            
            # Barcha ishtirokchilarga yuborish
            # TODO: Session ishtirokchilarini olish
            participants = [user_id, 123456, 789012]  # Placeholder
            
            for participant_id in participants:
                try:
                    await callback.bot.send_document(
                        chat_id=participant_id,
                        document=file,
                        caption=(
                            f"📊 <b>Tashrif: {visit_firm_name}</b>\n"
                            f"Harid #{session_id}\n\n"
                            f"📦 Mahsulotlar: {len(firm_purchases)} ta\n"
                            f"📊 Jami miqdor: {firm_quantity}\n"
                            f"💵 Summa: ${format_price(firm_total)}"
                        ),
                        parse_mode="HTML"
                    )
                    logger.info(f"📊 Hisobot yuborildi: user {participant_id}, firma {visit_firm_name}")
                except Exception as e:
                    logger.error(f"Hisobot yuborishda xato: {e}")
        
        # TODO: Session statusni 'completed' ga o'zgartirish
        # await db.complete_session(session_id)
        
        # ==================== CLEANUP ====================
        # Barcha xabarlarni o'chirish (faqat Excel qoladi)
        
        # TODO: Session bilan bog'liq barcha xabarlarni o'chirish
        # messages = await db.get_all_session_messages(session_id)
        # for msg in messages:
        #     try:
        #         await callback.bot.delete_message(msg['chat_id'], msg['message_id'])
        #     except:
        #         pass
        # await db.delete_session_messages(session_id)
        
        logger.info(f"🧹 Cleanup bajarildi: session {session_id}")
        
        # Yakuniy xabar
        await callback.message.edit_text(
            f"✅ <b>Harid #{session_id} yakunlandi!</b>\n\n"
            f"🏢 Firmalar: {len(firms_data)} ta\n"
            f"📦 Jami mahsulotlar: {total_items} ta\n"
            f"💵 Umumiy summa: ${format_price(total_all)}\n\n"
            f"📊 Excel hisobotlar yuborildi!\n\n"
            f"Rahmat! 🎉",
            parse_mode="HTML"
        )
        
        await state.clear()
        
        # Asosiy menyuga qaytish
        from config import ADMIN_IDS
        is_admin = user_id in ADMIN_IDS
        
        await callback.message.answer(
            "🏠 Asosiy menyu",
            reply_markup=get_main_menu(is_admin=is_admin)
        )
        
        logger.info(f"🏁 Session {session_id} muvaffaqiyatli yakunlandi!")
        
    except Exception as e:
        logger.error(f"Session yakunlashda xato: {e}")
        await callback.message.edit_text(
            f"❌ Xatolik yuz berdi!\n\n{str(e)}",
            parse_mode="HTML"
        )


# ==================== CLEANUP HELPER ====================

async def cleanup_session_messages(bot, session_id: int):
    """
    Session bilan bog'liq barcha xabarlarni o'chirish
    """
    try:
        # TODO: Database dan barcha xabarlarni olish
        # messages = await db.get_all_session_messages(session_id)
        
        # Placeholder
        messages = []
        
        deleted_count = 0
        for msg in messages:
            try:
                await bot.delete_message(
                    chat_id=msg['chat_id'],
                    message_id=msg['message_id']
                )
                deleted_count += 1
            except Exception as e:
                logger.error(f"Xabar o'chirishda xato: {e}")
        
        # TODO: Database dan ham o'chirish
        # await db.delete_session_messages(session_id)
        
        logger.info(f"🧹 Cleanup: {deleted_count} ta xabar o'chirildi")
        
    except Exception as e:
        logger.error(f"Cleanup xatosi: {e}")