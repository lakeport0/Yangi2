"""
Telegram Bot - Collaborative Purchase System
Asosiy ishga tushiruvchi fayl
"""
import asyncio
import sys
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from config import BOT_TOKEN, logger
from database import init_database
from handlers import get_all_routers


async def on_startup():
    """Bot ishga tushganda"""
    logger.info("🤖 Bot ishga tushmoqda...")
    
    # Database initialize
    await init_database()
    
    logger.info("✅ Bot tayyor!")


async def on_shutdown():
    """Bot to'xtaganda"""
    logger.info("🛑 Bot to'xtatilmoqda...")


async def main():
    """Asosiy funksiya"""
    # Bot va Dispatcher yaratish
    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(
            parse_mode=ParseMode.HTML
        )
    )
    
    dp = Dispatcher()
    
    # Startup va shutdown handlerlar
    dp.startup.register(on_startup)
    dp.shutdown.register(on_shutdown)
    
    # Routerlarni yuklash
    routers = get_all_routers()
    for i, router in enumerate(routers, 1):
        dp.include_router(router)
        logger.info(f"📦 Router #{i} yuklandi: {router.name if hasattr(router, 'name') else 'unnamed'}")
    
    logger.info(f"✅ Jami {len(routers)} ta router yuklandi")
    
    # Update handlerlarni ko'rsatish
    logger.info(f"🎯 Listening updates: {dp.resolve_used_update_types()}")
    
    # Polling boshlash
    try:
        logger.info("🚀 Polling boshlandi...")
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    except Exception as e:
        logger.error(f"❌ Xatolik: {e}")
    finally:
        await bot.session.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("🛑 Bot to'xtatildi (Ctrl+C)")
        sys.exit(0)