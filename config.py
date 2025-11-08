"""
Sozlamalar va konfiguratsiya
"""
import os
import logging
from dotenv import load_dotenv

# .env faylni yuklash
load_dotenv()

# Bot token
BOT_TOKEN = os.getenv("BOT_TOKEN")
if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN topilmadi! .env faylni tekshiring.")

# Admin ID'lar
ADMIN_IDS_STR = os.getenv("ADMIN_IDS", "")
ADMIN_IDS = [int(id.strip()) for id in ADMIN_IDS_STR.split(",") if id.strip()]

# Database yo'llari
DATABASE_PATH = os.getenv("DATABASE_PATH", "data/bot_database.db")
PRODUCTS_DB_PATH = os.getenv("PRODUCTS_DB_PATH", "data/products.db")

# Logging sozlamalari
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),  # Console ga chiqarish
        logging.FileHandler('bot.log', encoding='utf-8')  # Faylga yozish
    ]
)

# Aiogram loglarini ham ko'rsatish
logging.getLogger('aiogram').setLevel(logging.INFO)
logging.getLogger('aiogram.event').setLevel(logging.INFO)

logger = logging.getLogger(__name__)

# Session sozlamalari
SESSION_CODE_LENGTH = 6  # 6 raqamli kod
MAX_PARTICIPANTS = 10    # Maksimal ishtirokchilar soni
FIRM_LOCK_TIMEOUT = 3600  # 1 soat (sekund)

# Message cleanup sozlamalari
CLEANUP_ON_FINISH = True  # Yakunlanganda xabarlarni o'chirish
KEEP_EXCEL_ONLY = True    # Faqat Excel ni qoldirish

# Excel sozlamalari
EXCEL_BUFFER_SIZE = 10 * 1024 * 1024  # 10MB

logger.info("✅ Config yuklandi")
logger.info(f"📊 Database: {DATABASE_PATH}")
logger.info(f"🔐 Admin'lar: {len(ADMIN_IDS)} ta")