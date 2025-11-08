@echo off
echo 🤖 Telegram Bot - Collaborative Purchase System
echo ==============================================

REM Virtual environment tekshirish
if not exist "venv" (
    echo 📦 Virtual environment yaratilmoqda...
    python -m venv venv
)

REM Virtual environment faollashtirish
call venv\Scripts\activate.bat

REM Kutubxonalarni o'rnatish
echo 📥 Kutubxonalar o'rnatilmoqda...
pip install -r requirements.txt --quiet

REM Database yaratish
if not exist "data\bot_database.db" (
    echo 🗄️ Database yaratilmoqda...
    python database.py
)

REM Botni ishga tushirish
echo 🚀 Bot ishga tushirilmoqda...
python main.py

pause