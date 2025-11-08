"""
FSM States - Barcha holatlar
"""
from aiogram.fsm.state import State, StatesGroup


class PurchaseStates(StatesGroup):
    """Harid jarayoni holatlari"""
    
    # Session boshqaruvi
    choosing_session = State()          # Session tanlash (yangi/mavjud)
    entering_session_code = State()     # Session code kiritish
    
    # Mahsulot tanlash
    selecting_method = State()          # Usul tanlash (qo'lda/excel/qidiruv)
    waiting_excel_file = State()        # Excel fayl kutish
    searching = State()                 # Qidiruv
    
    # Firma va kategoriya
    selecting_firm = State()            # Firma tanlash
    waiting_firm_unlock = State()       # Firma lock kutish
    selecting_category = State()        # Kategoriya tanlash
    selecting_product = State()         # Mahsulot tanlash
    
    # Miqdor va narx
    entering_quantity = State()         # Miqdor tanlash
    entering_quantity_manual = State()  # Qo'lda miqdor
    editing_item = State()              # Miqdor tahrirlash
    editing_price = State()             # Narx tahrirlash
    
    # Tasdiqlash
    confirming_in_firm = State()        # Firmada tasdiqlash
    viewing_list = State()              # Ro'yxat ko'rish
    
    # Yakunlash
    finishing_purchase = State()        # Haridni yakunlash


class AdminStates(StatesGroup):
    """Admin holatlari"""
    
    # Mahsulot qo'shish
    product_name = State()
    product_category = State()
    product_firm = State()
    product_price = State()
    product_photo = State()
    product_description = State()
    
    # Mahsulot tahrirlash
    editing_product = State()
    edit_product_field = State()
    
    # Firma boshqaruvi
    firm_name = State()
    editing_firm = State()
    
    # Kategoriya boshqaruvi
    category_name = State()
    editing_category = State()
    
    # Import/Export
    import_excel = State()
    import_photos = State()