# 🛒 Telegram Harid Boti (Collaborative)

Multi-user real-time harid tizimi

## ✨ Xususiyatlar

- 👥 Ko'p foydalanuvchi rejimi
- 🔄 Real-time sinxronizatsiya
- 🔒 Firma lock tizimi
- 📊 Firma va user bo'yicha hisobotlar
- 🧹 Avtomatik cleanup

## 📦 O'rnatish
```bash
# 1. Loyihani clone qilish
git clone <repository>
cd telegram_bot_collaborative

# 2. Virtual environment yaratish
python -m venv venv
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate     # Windows

# 3. Kutubxonalarni o'rnatish
pip install -r requirements.txt

# 4. .env faylni sozlash
cp .env.example .env
# .env da BOT_TOKEN va ADMIN_IDS ni to'ldiring

# 5. Database yaratish
python database.py

# 6. Botni ishga tushirish
python main.py
```

## 🎯 Qanday ishlaydi?

### 1. Session yaratish
- User yangi harid boshlaydi
- 6 raqamli kod generatsiya qilinadi
- Boshqa userlar bu kod bilan qo'shilishi mumkin

### 2. Firma lock
- User firmaga kirsa, u firma lock qilinadi
- Boshqa userlar o'sha firmaga kira olmaydi
- Chiqqunicha lock ochilmaydi

### 3. Real-time sync
- Bir user tasdiqlasa, boshqalardan ham o'chadi
- Barcha amallar darhol sinxronlanadi

### 4. Hisobot
- Firma bo'yicha Excel hisoboti
- Har mahsulot yonida tasdiqlagan user
- Yakunlanganda barcha xabarlar o'chadi

## 📱 Komandalar

- `/start` - Botni boshlash
- `/join <kod>` - Session ga qo'shilish
- `/mysessions` - Mening sessiyalarim
- `/help` - Yordam

## 👨‍💻 Admin komandalar

- `/admin` - Admin panel
- `/users` - Foydalanuvchilar
- `/stats` - Statistika

## 🔧 Texnologiyalar

- Python 3.10+
- aiogram 3.7+
- SQLite3
- pandas
- openpyxl

## 📄 Litsenziya

MIT License

## 🤝 Hissa qo'shish

Pull request'lar xush kelibsiz!

## 📞 Aloqa

Issues orqali bog'laning