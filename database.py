"""
Database boshqaruvi - SQLite
Barcha jadvallar va CRUD operatsiyalar
"""
import aiosqlite
import json
from datetime import datetime, timezone, timedelta
from typing import Optional, List, Dict, Tuple
from pathlib import Path

from config import logger, DATABASE_PATH

# Database faylini yaratish
Path(DATABASE_PATH).parent.mkdir(parents=True, exist_ok=True)


class Database:
    """Database boshqaruvchi klass"""
    
    def __init__(self, db_path: str = DATABASE_PATH):
        self.db_path = db_path
        logger.info(f"🗄️ Database: {db_path}")
    
    async def init_db(self):
        """Database yaratish va jadvallarni sozlash"""
        async with aiosqlite.connect(self.db_path) as conn:
            # Users
            await conn.execute('''
                CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY,
                    username TEXT,
                    first_name TEXT,
                    last_name TEXT,
                    is_admin BOOLEAN DEFAULT 0,
                    is_active BOOLEAN DEFAULT 1,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    last_active TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Purchase Sessions
            await conn.execute('''
                CREATE TABLE IF NOT EXISTS purchase_sessions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_code TEXT UNIQUE NOT NULL,
                    creator_user_id INTEGER NOT NULL,
                    participants TEXT NOT NULL DEFAULT '[]',
                    firm_locks TEXT DEFAULT '{}',
                    status TEXT DEFAULT 'active',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    completed_at TIMESTAMP,
                    FOREIGN KEY (creator_user_id) REFERENCES users(user_id)
                )
            ''')
            
            # Purchase Items (tasdiqlanmaganlar)
            await conn.execute('''
                CREATE TABLE IF NOT EXISTS purchase_items (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id INTEGER NOT NULL,
                    product_id INTEGER NOT NULL,
                    quantity INTEGER NOT NULL,
                    price REAL NOT NULL,
                    total_price REAL NOT NULL,
                    added_by_user_id INTEGER NOT NULL,
                    added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (session_id) REFERENCES purchase_sessions(id),
                    FOREIGN KEY (added_by_user_id) REFERENCES users(user_id)
                )
            ''')
            
            # Purchases (tasdiqlanganlar)
            await conn.execute('''
                CREATE TABLE IF NOT EXISTS purchases (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id INTEGER NOT NULL,
                    user_id INTEGER NOT NULL,
                    username TEXT,
                    first_name TEXT,
                    product_id INTEGER NOT NULL,
                    firm_id INTEGER,
                    visit_firm_id INTEGER,
                    quantity INTEGER NOT NULL,
                    unit_price REAL NOT NULL,
                    total_price REAL NOT NULL,
                    confirmed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (session_id) REFERENCES purchase_sessions(id),
                    FOREIGN KEY (user_id) REFERENCES users(user_id)
                )
            ''')
            
            # Message Tracking
            await conn.execute('''
                CREATE TABLE IF NOT EXISTS purchase_messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id INTEGER NOT NULL,
                    item_id INTEGER NOT NULL,
                    user_id INTEGER NOT NULL,
                    chat_id INTEGER NOT NULL,
                    message_id INTEGER NOT NULL,
                    message_type TEXT DEFAULT 'product',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (session_id) REFERENCES purchase_sessions(id),
                    FOREIGN KEY (user_id) REFERENCES users(user_id),
                    UNIQUE(session_id, item_id, user_id)
                )
            ''')
            
            # Firm Locks
            await conn.execute('''
                CREATE TABLE IF NOT EXISTS firm_locks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id INTEGER NOT NULL,
                    firm_id INTEGER NOT NULL,
                    locked_by_user_id INTEGER NOT NULL,
                    locked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (session_id) REFERENCES purchase_sessions(id),
                    FOREIGN KEY (locked_by_user_id) REFERENCES users(user_id),
                    UNIQUE(session_id, firm_id)
                )
            ''')
            
            # Products (eski bazadan)
            await conn.execute('''
                CREATE TABLE IF NOT EXISTS products (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    category_id INTEGER,
                    firm_id INTEGER,
                    price REAL DEFAULT 0,
                    previous_price REAL DEFAULT 0,
                    cheapest_price REAL DEFAULT 0,
                    photo_path TEXT,
                    description TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Firms
            await conn.execute('''
                CREATE TABLE IF NOT EXISTS firms (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Categories
            await conn.execute('''
                CREATE TABLE IF NOT EXISTS categories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Indexes
            await conn.execute('CREATE INDEX IF NOT EXISTS idx_purchase_items_session ON purchase_items(session_id)')
            await conn.execute('CREATE INDEX IF NOT EXISTS idx_purchases_session ON purchases(session_id)')
            await conn.execute('CREATE INDEX IF NOT EXISTS idx_purchase_messages_session ON purchase_messages(session_id)')
            await conn.execute('CREATE INDEX IF NOT EXISTS idx_firm_locks_session ON firm_locks(session_id, firm_id)')
            
            await conn.commit()
            logger.info("✅ Database initialized")
    
    # ==================== USERS ====================
    
    async def add_or_update_user(self, user_id: int, username: str = None, 
                                 first_name: str = None, last_name: str = None) -> bool:
        """User qo'shish yoki yangilash"""
        try:
            async with aiosqlite.connect(self.db_path) as conn:
                await conn.execute('''
                    INSERT INTO users (user_id, username, first_name, last_name, last_active)
                    VALUES (?, ?, ?, ?, ?)
                    ON CONFLICT(user_id) DO UPDATE SET
                        username = excluded.username,
                        first_name = excluded.first_name,
                        last_name = excluded.last_name,
                        last_active = excluded.last_active
                ''', (user_id, username, first_name, last_name, datetime.now().isoformat()))
                await conn.commit()
                return True
        except Exception as e:
            logger.error(f"User qo'shishda xato: {e}")
            return False
    
    async def get_user(self, user_id: int) -> Optional[Dict]:
        """User ma'lumotlarini olish"""
        try:
            async with aiosqlite.connect(self.db_path) as conn:
                conn.row_factory = aiosqlite.Row
                async with conn.execute('SELECT * FROM users WHERE user_id = ?', (user_id,)) as cursor:
                    row = await cursor.fetchone()
                    return dict(row) if row else None
        except Exception as e:
            logger.error(f"User olishda xato: {e}")
            return None
    
    async def is_admin(self, user_id: int) -> bool:
        """User admin mi?"""
        user = await self.get_user(user_id)
        return user.get('is_admin', False) if user else False
    
    # ==================== SESSIONS ====================
    
    async def create_session(self, session_code: str, creator_user_id: int) -> Optional[int]:
        """Yangi session yaratish"""
        try:
            async with aiosqlite.connect(self.db_path) as conn:
                cursor = await conn.execute('''
                    INSERT INTO purchase_sessions (session_code, creator_user_id, participants)
                    VALUES (?, ?, ?)
                ''', (session_code, creator_user_id, json.dumps([creator_user_id])))
                await conn.commit()
                return cursor.lastrowid
        except Exception as e:
            logger.error(f"Session yaratishda xato: {e}")
            return None
    
    async def get_session(self, session_id: int) -> Optional[Dict]:
        """Session ma'lumotlarini olish"""
        try:
            async with aiosqlite.connect(self.db_path) as conn:
                conn.row_factory = aiosqlite.Row
                async with conn.execute('SELECT * FROM purchase_sessions WHERE id = ?', (session_id,)) as cursor:
                    row = await cursor.fetchone()
                    if row:
                        session = dict(row)
                        session['participants'] = json.loads(session['participants'])
                        session['firm_locks'] = json.loads(session.get('firm_locks', '{}'))
                        return session
                    return None
        except Exception as e:
            logger.error(f"Session olishda xato: {e}")
            return None
    
    async def get_session_by_code(self, session_code: str) -> Optional[Dict]:
        """Session code orqali topish"""
        try:
            async with aiosqlite.connect(self.db_path) as conn:
                conn.row_factory = aiosqlite.Row
                async with conn.execute('SELECT * FROM purchase_sessions WHERE session_code = ?', (session_code,)) as cursor:
                    row = await cursor.fetchone()
                    if row:
                        session = dict(row)
                        session['participants'] = json.loads(session['participants'])
                        session['firm_locks'] = json.loads(session.get('firm_locks', '{}'))
                        return session
                    return None
        except Exception as e:
            logger.error(f"Session topishda xato: {e}")
            return None
    
    async def add_participant(self, session_id: int, user_id: int) -> bool:
        """Session ga ishtirokchi qo'shish"""
        try:
            session = await self.get_session(session_id)
            if not session:
                return False
            
            participants = session['participants']
            if user_id not in participants:
                participants.append(user_id)
                
                async with aiosqlite.connect(self.db_path) as conn:
                    await conn.execute('''
                        UPDATE purchase_sessions SET participants = ? WHERE id = ?
                    ''', (json.dumps(participants), session_id))
                    await conn.commit()
                
                logger.info(f"✅ Participant qo'shildi: user {user_id}, session {session_id}")
                return True
            return False
        except Exception as e:
            logger.error(f"Participant qo'shishda xato: {e}")
            return False
    
    async def remove_participant(self, session_id: int, user_id: int) -> bool:
        """Session dan ishtirokchini o'chirish"""
        try:
            session = await self.get_session(session_id)
            if not session:
                return False
            
            participants = session['participants']
            if user_id in participants:
                participants.remove(user_id)
                
                async with aiosqlite.connect(self.db_path) as conn:
                    await conn.execute('''
                        UPDATE purchase_sessions SET participants = ? WHERE id = ?
                    ''', (json.dumps(participants), session_id))
                    await conn.commit()
                
                logger.info(f"🚪 Participant o'chirildi: user {user_id}, session {session_id}")
                return True
            return False
        except Exception as e:
            logger.error(f"Participant o'chirishda xato: {e}")
            return False
    
    async def get_user_sessions(self, user_id: int, status: str = 'active') -> List[Dict]:
        """User sessiyalarini olish"""
        try:
            async with aiosqlite.connect(self.db_path) as conn:
                conn.row_factory = aiosqlite.Row
                async with conn.execute('''
                    SELECT * FROM purchase_sessions 
                    WHERE status = ? 
                    ORDER BY created_at DESC
                ''', (status,)) as cursor:
                    sessions = []
                    async for row in cursor:
                        session = dict(row)
                        participants = json.loads(session['participants'])
                        if user_id in participants:
                            session['participants'] = participants
                            session['firm_locks'] = json.loads(session.get('firm_locks', '{}'))
                            sessions.append(session)
                    return sessions
        except Exception as e:
            logger.error(f"User sessiyalarini olishda xato: {e}")
            return []
    
    async def complete_session(self, session_id: int) -> bool:
        """Session ni yakunlash"""
        try:
            async with aiosqlite.connect(self.db_path) as conn:
                await conn.execute('''
                    UPDATE purchase_sessions 
                    SET status = 'completed', completed_at = ?
                    WHERE id = ?
                ''', (datetime.now().isoformat(), session_id))
                await conn.commit()
                logger.info(f"🏁 Session yakunlandi: {session_id}")
                return True
        except Exception as e:
            logger.error(f"Session yakunlashda xato: {e}")
            return False
    
    # ==================== FIRM LOCKS ====================
    
    async def lock_firm(self, session_id: int, firm_id: int, user_id: int) -> bool:
        """Firmani lock qilish"""
        try:
            async with aiosqlite.connect(self.db_path) as conn:
                await conn.execute('''
                    INSERT OR REPLACE INTO firm_locks (session_id, firm_id, locked_by_user_id, locked_at)
                    VALUES (?, ?, ?, ?)
                ''', (session_id, firm_id, user_id, datetime.now().isoformat()))
                await conn.commit()
                logger.info(f"🔒 Firma locked: {firm_id} by user {user_id}")
                return True
        except Exception as e:
            logger.error(f"Firma lock qilishda xato: {e}")
            return False
    
    async def unlock_firm(self, session_id: int, firm_id: int) -> bool:
        """Firma lock ni ochish"""
        try:
            async with aiosqlite.connect(self.db_path) as conn:
                await conn.execute('''
                    DELETE FROM firm_locks WHERE session_id = ? AND firm_id = ?
                ''', (session_id, firm_id))
                await conn.commit()
                logger.info(f"🔓 Firma unlocked: {firm_id}")
                return True
        except Exception as e:
            logger.error(f"Firma unlock qilishda xato: {e}")
            return False
    
    async def is_firm_locked(self, session_id: int, firm_id: int) -> bool:
        """Firma locked mi?"""
        try:
            async with aiosqlite.connect(self.db_path) as conn:
                async with conn.execute('''
                    SELECT COUNT(*) FROM firm_locks WHERE session_id = ? AND firm_id = ?
                ''', (session_id, firm_id)) as cursor:
                    row = await cursor.fetchone()
                    return row[0] > 0 if row else False
        except Exception as e:
            logger.error(f"Firma lock tekshirishda xato: {e}")
            return False
    
    async def get_firm_locker(self, session_id: int, firm_id: int) -> Optional[int]:
        """Firmani kim lock qilgan?"""
        try:
            async with aiosqlite.connect(self.db_path) as conn:
                async with conn.execute('''
                    SELECT locked_by_user_id FROM firm_locks 
                    WHERE session_id = ? AND firm_id = ?
                ''', (session_id, firm_id)) as cursor:
                    row = await cursor.fetchone()
                    return row[0] if row else None
        except Exception as e:
            logger.error(f"Firm locker olishda xato: {e}")
            return None
    
    # ==================== PURCHASE ITEMS ====================
    
    async def add_purchase_item(self, session_id: int, product_id: int, 
                               quantity: int, price: float, user_id: int) -> Optional[int]:
        """Haridga mahsulot qo'shish"""
        try:
            total_price = price * quantity
            async with aiosqlite.connect(self.db_path) as conn:
                cursor = await conn.execute('''
                    INSERT INTO purchase_items 
                    (session_id, product_id, quantity, price, total_price, added_by_user_id)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (session_id, product_id, quantity, price, total_price, user_id))
                await conn.commit()
                logger.info(f"➕ Item qo'shildi: product {product_id}, qty {quantity}")
                return cursor.lastrowid
        except Exception as e:
            logger.error(f"Item qo'shishda xato: {e}")
            return None
    
    async def get_purchase_items(self, session_id: int) -> List[Dict]:
        """Session itemlarini olish"""
        try:
            async with aiosqlite.connect(self.db_path) as conn:
                conn.row_factory = aiosqlite.Row
                async with conn.execute('''
                    SELECT pi.*, p.name as product_name, p.firm_id, 
                           f.name as firm_name
                    FROM purchase_items pi
                    LEFT JOIN products p ON pi.product_id = p.id
                    LEFT JOIN firms f ON p.firm_id = f.id
                    WHERE pi.session_id = ?
                    ORDER BY pi.added_at DESC
                ''', (session_id,)) as cursor:
                    return [dict(row) for row in await cursor.fetchall()]
        except Exception as e:
            logger.error(f"Items olishda xato: {e}")
            return []
    
    async def get_purchase_item(self, item_id: int) -> Optional[Dict]:
        """Bitta itemni olish"""
        try:
            async with aiosqlite.connect(self.db_path) as conn:
                conn.row_factory = aiosqlite.Row
                async with conn.execute('''
                    SELECT pi.*, p.name as product_name
                    FROM purchase_items pi
                    LEFT JOIN products p ON pi.product_id = p.id
                    WHERE pi.id = ?
                ''', (item_id,)) as cursor:
                    row = await cursor.fetchone()
                    return dict(row) if row else None
        except Exception as e:
            logger.error(f"Item olishda xato: {e}")
            return None
    
    async def update_item_quantity(self, item_id: int, quantity: int) -> bool:
        """Item miqdorini yangilash"""
        try:
            async with aiosqlite.connect(self.db_path) as conn:
                await conn.execute('''
                    UPDATE purchase_items 
                    SET quantity = ?, total_price = price * ?
                    WHERE id = ?
                ''', (quantity, quantity, item_id))
                await conn.commit()
                return True
        except Exception as e:
            logger.error(f"Item qty yangilashda xato: {e}")
            return False
    
    async def update_item_price(self, item_id: int, price: float) -> bool:
        """Item narxini yangilash"""
        try:
            async with aiosqlite.connect(self.db_path) as conn:
                await conn.execute('''
                    UPDATE purchase_items 
                    SET price = ?, total_price = ? * quantity
                    WHERE id = ?
                ''', (price, price, item_id))
                await conn.commit()
                return True
        except Exception as e:
            logger.error(f"Item price yangilashda xato: {e}")
            return False
    
    async def remove_purchase_item(self, item_id: int) -> bool:
        """Itemni o'chirish"""
        try:
            async with aiosqlite.connect(self.db_path) as conn:
                await conn.execute('DELETE FROM purchase_items WHERE id = ?', (item_id,))
                await conn.commit()
                return True
        except Exception as e:
            logger.error(f"Item o'chirishda xato: {e}")
            return False
    
    # ==================== PURCHASES (tasdiqlangan) ====================
    
    async def add_confirmed_purchase(self, session_id: int, user_id: int,
                                    username: str, first_name: str,
                                    product_id: int, firm_id: int, 
                                    visit_firm_id: int, quantity: int,
                                    unit_price: float, total_price: float,
                                    confirmed_at: str) -> Optional[int]:
        """Tasdiqlangan haridni saqlash"""
        try:
            async with aiosqlite.connect(self.db_path) as conn:
                cursor = await conn.execute('''
                    INSERT INTO purchases 
                    (session_id, user_id, username, first_name, product_id, 
                     firm_id, visit_firm_id, quantity, unit_price, total_price, confirmed_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (session_id, user_id, username, first_name, product_id,
                      firm_id, visit_firm_id, quantity, unit_price, total_price, confirmed_at))
                await conn.commit()
                logger.info(f"✅ Purchase saqlandi: ID {cursor.lastrowid}")
                return cursor.lastrowid
        except Exception as e:
            logger.error(f"Purchase saqlashda xato: {e}")
            return None
    
    async def get_session_purchases(self, session_id: int) -> List[Dict]:
        """Session bo'yicha tasdiqlangan haridlar"""
        try:
            async with aiosqlite.connect(self.db_path) as conn:
                conn.row_factory = aiosqlite.Row
                async with conn.execute('''
                    SELECT p.*, pr.name as product_name,
                           f1.name as firm_name,
                           f2.name as visit_firm_name
                    FROM purchases p
                    LEFT JOIN products pr ON p.product_id = pr.id
                    LEFT JOIN firms f1 ON p.firm_id = f1.id
                    LEFT JOIN firms f2 ON p.visit_firm_id = f2.id
                    WHERE p.session_id = ?
                    ORDER BY p.confirmed_at DESC
                ''', (session_id,)) as cursor:
                    return [dict(row) for row in await cursor.fetchall()]
        except Exception as e:
            logger.error(f"Purchases olishda xato: {e}")
            return []
    
    # ==================== MESSAGE TRACKING ====================
    
    async def track_message(self, session_id: int, item_id: int, 
                           user_id: int, chat_id: int, message_id: int) -> bool:
        """Xabarni tracking ga qo'shish"""
        try:
            async with aiosqlite.connect(self.db_path) as conn:
                await conn.execute('''
                    INSERT OR REPLACE INTO purchase_messages 
                    (session_id, item_id, user_id, chat_id, message_id)
                    VALUES (?, ?, ?, ?, ?)
                ''', (session_id, item_id, user_id, chat_id, message_id))
                await conn.commit()
                return True
        except Exception as e:
            logger.error(f"Message track qilishda xato: {e}")
            return False
    
    async def get_item_messages(self, session_id: int, item_id: int) -> List[Dict]:
        """Item uchun barcha xabarlar"""
        try:
            async with aiosqlite.connect(self.db_path) as conn:
                conn.row_factory = aiosqlite.Row
                async with conn.execute('''
                    SELECT * FROM purchase_messages 
                    WHERE session_id = ? AND item_id = ?
                ''', (session_id, item_id)) as cursor:
                    return [dict(row) for row in await cursor.fetchall()]
        except Exception as e:
            logger.error(f"Item messages olishda xato: {e}")
            return []
    
    async def delete_item_messages(self, session_id: int, item_id: int) -> bool:
        """Item xabarlarini o'chirish"""
        try:
            async with aiosqlite.connect(self.db_path) as conn:
                await conn.execute('''
                    DELETE FROM purchase_messages 
                    WHERE session_id = ? AND item_id = ?
                ''', (session_id, item_id))
                await conn.commit()
                return True
        except Exception as e:
            logger.error(f"Messages o'chirishda xato: {e}")
            return False
    
    async def get_all_session_messages(self, session_id: int) -> List[Dict]:
        """Session barcha xabarlari"""
        try:
            async with aiosqlite.connect(self.db_path) as conn:
                conn.row_factory = aiosqlite.Row
                async with conn.execute('''
                    SELECT * FROM purchase_messages WHERE session_id = ?
                ''', (session_id,)) as cursor:
                    return [dict(row) for row in await cursor.fetchall()]
        except Exception as e:
            logger.error(f"Session messages olishda xato: {e}")
            return []
    
    async def delete_session_messages(self, session_id: int) -> bool:
        """Session barcha xabarlarini o'chirish"""
        try:
            async with aiosqlite.connect(self.db_path) as conn:
                await conn.execute('DELETE FROM purchase_messages WHERE session_id = ?', (session_id,))
                await conn.commit()
                return True
        except Exception as e:
            logger.error(f"Session messages o'chirishda xato: {e}")
            return False
    
    # ==================== PRODUCTS (basic) ====================
    
    async def get_product(self, product_id: int) -> Optional[Dict]:
        """Mahsulot ma'lumotlarini olish"""
        try:
            async with aiosqlite.connect(self.db_path) as conn:
                conn.row_factory = aiosqlite.Row
                async with conn.execute('''
                    SELECT p.*, c.name as category_name, f.name as firm_name
                    FROM products p
                    LEFT JOIN categories c ON p.category_id = c.id
                    LEFT JOIN firms f ON p.firm_id = f.id
                    WHERE p.id = ?
                ''', (product_id,)) as cursor:
                    row = await cursor.fetchone()
                    return dict(row) if row else None
        except Exception as e:
            logger.error(f"Product olishda xato: {e}")
            return None
    
    async def get_products_by_category(self, category_id: int) -> List[Dict]:
        """Kategoriya bo'yicha mahsulotlar"""
        try:
            async with aiosqlite.connect(self.db_path) as conn:
                conn.row_factory = aiosqlite.Row
                async with conn.execute('''
                    SELECT p.*, c.name as category_name, f.name as firm_name
                    FROM products p
                    LEFT JOIN categories c ON p.category_id = c.id
                    LEFT JOIN firms f ON p.firm_id = f.id
                    WHERE p.category_id = ?
                    ORDER BY p.name
                ''', (category_id,)) as cursor:
                    return [dict(row) for row in await cursor.fetchall()]
        except Exception as e:
            logger.error(f"Products olishda xato: {e}")
            return []
    
    async def get_firms(self) -> List[Dict]:
        """Barcha firmalar"""
        try:
            async with aiosqlite.connect(self.db_path) as conn:
                conn.row_factory = aiosqlite.Row
                async with conn.execute('SELECT * FROM firms ORDER BY name') as cursor:
                    return [dict(row) for row in await cursor.fetchall()]
        except Exception as e:
            logger.error(f"Firms olishda xato: {e}")
            return []
    
    async def get_firm(self, firm_id: int) -> Optional[Dict]:
        """Bitta firma"""
        try:
            async with aiosqlite.connect(self.db_path) as conn:
                conn.row_factory = aiosqlite.Row
                async with conn.execute('SELECT * FROM firms WHERE id = ?', (firm_id,)) as cursor:
                    row = await cursor.fetchone()
                    return dict(row) if row else None
        except Exception as e:
            logger.error(f"Firm olishda xato: {e}")
            return None
    
    async def get_categories(self) -> List[Dict]:
        """Barcha kategoriyalar"""
        try:
            async with aiosqlite.connect(self.db_path) as conn:
                conn.row_factory = aiosqlite.Row
                async with conn.execute('SELECT * FROM categories ORDER BY name') as cursor:
                    return [dict(row) for row in await cursor.fetchall()]
        except Exception as e:
            logger.error(f"Categories olishda xato: {e}")
            return []
    
    async def get_category(self, category_id: int) -> Optional[Dict]:
        """Bitta kategoriya"""
        try:
            async with aiosqlite.connect(self.db_path) as conn:
                conn.row_factory = aiosqlite.Row
                async with conn.execute('SELECT * FROM categories WHERE id = ?', (category_id,)) as cursor:
                    row = await cursor.fetchone()
                    return dict(row) if row else None
        except Exception as e:
            logger.error(f"Category olishda xato: {e}")
            return None

# ==================== ADMIN: CREATE/UPDATE/DELETE ====================
    
    async def create_firm(self, name: str) -> Optional[int]:
        """Yangi firma yaratish"""
        try:
            async with aiosqlite.connect(self.db_path) as conn:
                cursor = await conn.execute(
                    'INSERT INTO firms (name) VALUES (?)', (name,)
                )
                await conn.commit()
                logger.info(f"✅ Firma yaratildi: {name}")
                return cursor.lastrowid
        except Exception as e:
            logger.error(f"Firma yaratishda xato: {e}")
            return None
    
    async def create_category(self, name: str) -> Optional[int]:
        """Yangi kategoriya yaratish"""
        try:
            async with aiosqlite.connect(self.db_path) as conn:
                cursor = await conn.execute(
                    'INSERT INTO categories (name) VALUES (?)', (name,)
                )
                await conn.commit()
                logger.info(f"✅ Kategoriya yaratildi: {name}")
                return cursor.lastrowid
        except Exception as e:
            logger.error(f"Kategoriya yaratishda xato: {e}")
            return None
    
    async def create_product(self, name: str, category_id: int = None, 
                           firm_id: int = None, price: float = 0,
                           photo_path: str = None, description: str = None) -> Optional[int]:
        """Yangi mahsulot yaratish"""
        try:
            async with aiosqlite.connect(self.db_path) as conn:
                cursor = await conn.execute('''
                    INSERT INTO products (name, category_id, firm_id, price, photo_path, description)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (name, category_id, firm_id, price, photo_path, description))
                await conn.commit()
                logger.info(f"✅ Mahsulot yaratildi: {name}")
                return cursor.lastrowid
        except Exception as e:
            logger.error(f"Mahsulot yaratishda xato: {e}")
            return None
    
    async def update_product(self, product_id: int, **kwargs) -> bool:
        """Mahsulot yangilash"""
        try:
            fields = []
            values = []
            for key, value in kwargs.items():
                if value is not None:
                    fields.append(f"{key} = ?")
                    values.append(value)
            
            if not fields:
                return False
            
            values.append(product_id)
            query = f"UPDATE products SET {', '.join(fields)} WHERE id = ?"
            
            async with aiosqlite.connect(self.db_path) as conn:
                await conn.execute(query, values)
                await conn.commit()
                logger.info(f"✅ Mahsulot yangilandi: {product_id}")
                return True
        except Exception as e:
            logger.error(f"Mahsulot yangilashda xato: {e}")
            return False
    
    async def delete_product(self, product_id: int) -> bool:
        """Mahsulot o'chirish"""
        try:
            async with aiosqlite.connect(self.db_path) as conn:
                await conn.execute('DELETE FROM products WHERE id = ?', (product_id,))
                await conn.commit()
                logger.info(f"🗑 Mahsulot o'chirildi: {product_id}")
                return True
        except Exception as e:
            logger.error(f"Mahsulot o'chirishda xato: {e}")
            return False
    
    async def update_product_photo(self, product_id: int, photo_path: str) -> bool:
        """Mahsulot rasmini yangilash"""
        try:
            async with aiosqlite.connect(self.db_path) as conn:
                await conn.execute(
                    'UPDATE products SET photo_path = ? WHERE id = ?',
                    (photo_path, product_id)
                )
                await conn.commit()
                logger.info(f"📷 Rasm yangilandi: product {product_id}")
                return True
        except Exception as e:
            logger.error(f"Rasm yangilashda xato: {e}")
            return False
    
    async def get_all_products(self, limit: int = 1000) -> List[Dict]:
        """Barcha mahsulotlar"""
        try:
            async with aiosqlite.connect(self.db_path) as conn:
                conn.row_factory = aiosqlite.Row
                async with conn.execute('''
                    SELECT p.*, c.name as category_name, f.name as firm_name
                    FROM products p
                    LEFT JOIN categories c ON p.category_id = c.id
                    LEFT JOIN firms f ON p.firm_id = f.id
                    ORDER BY p.name
                    LIMIT ?
                ''', (limit,)) as cursor:
                    return [dict(row) for row in await cursor.fetchall()]
        except Exception as e:
            logger.error(f"Mahsulotlar olishda xato: {e}")
            return []

# Global database instance
db = Database()


# Database initialize qilish funksiyasi
async def init_database():
    """Database ni initialize qilish"""
    await db.init_db()
    logger.info("✅ Database tayyor")


if __name__ == "__main__":
    import asyncio
    asyncio.run(init_database())