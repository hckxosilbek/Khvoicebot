from __future__ import annotations
from datetime import datetime, timedelta
import sqlite3

async def get_or_create_user(
    pool: sqlite3.Connection,
    user_id: int,
    username: str = "",
    full_name: str = "",
) -> dict:
    """Foydalanuvchini bazadan qidiradi, yo'q bo'lsa yangi ochadi (SQLite versiya)."""
    cursor = pool.cursor()
    
    # Userni tekshirish
    cursor.execute("SELECT user_id, username, full_name, daily_voice_limit_seconds FROM users WHERE user_id = ?", (user_id,))
    row = cursor.fetchone()
    
    if not row:
        # Yangi user qo'shish
        created_at = datetime.now().isoformat()
        cursor.execute(
            "INSERT INTO users (user_id, username, full_name, created_at, daily_voice_limit_seconds) VALUES (?, ?, ?, ?, ?)",
            (user_id, username, full_name, created_at, 300)
        )
        pool.commit()
        
        return {
            "user_id": user_id,
            "username": username,
            "full_name": full_name,
            "daily_voice_limit_seconds": 300
        }
        
    return {
        "user_id": row[0],
        "username": row[1],
        "full_name": row[2],
        "daily_voice_limit_seconds": row[3]
    }

async def check_user_limit(pool: sqlite3.Connection, user_id: int, duration_seconds: int) -> tuple[bool, int]:
    """Foydalanuvchining kunlik limitini tekshirish."""
    cursor = pool.cursor()
    
    # User limitini olish
    cursor.execute("SELECT daily_voice_limit_seconds FROM users WHERE user_id = ?", (user_id,))
    res = cursor.fetchone()
    limit = res[0] if res else 300
    
    # Bugungi ishlatilgan vaqtni hisoblash
    today_start = datetime.now().strftime("%Y-%m-%d") + "T00:00:00"
    cursor.execute("SELECT SUM(duration) FROM voice_logs WHERE user_id = ? AND timestamp >= ?", (user_id, today_start))
    used = cursor.fetchone()[0]
    used_seconds = used if used else 0
    
    if used_seconds + duration_seconds > limit:
        remaining = limit - used_seconds
        return False, max(0, remaining)
        
    # Logga yozish
    timestamp = datetime.now().isoformat()
    cursor.execute("INSERT INTO voice_logs (user_id, duration, timestamp) VALUES (?, ?, ?)", (user_id, duration_seconds, timestamp))
    pool.commit()
    
    return True, limit - (used_seconds + duration_seconds)

async def get_user_stats(pool: sqlite3.Connection, user_id: int) -> dict:
    """Foydalanuvchining shaxsiy statistikasini olish (SQLite versiya)."""
    cursor = pool.cursor()
    
    # Umumiy limitni olish
    cursor.execute("SELECT daily_voice_limit_seconds FROM users WHERE user_id = ?", (user_id,))
    res = cursor.fetchone()
    limit = res[0] if res else 300
    
    # Bugungi ishlatilgan vaqt
    today_start = datetime.now().strftime("%Y-%m-%d") + "T00:00:00"
    cursor.execute("SELECT SUM(duration) FROM voice_logs WHERE user_id = ? AND timestamp >= ?", (user_id, today_start))
    used = cursor.fetchone()[0]
    used_seconds = used if used else 0
    
    # Jami yuborilgan ovozlar soni
    cursor.execute("SELECT COUNT(id) FROM voice_logs WHERE user_id = ?", (user_id,))
    total_voices = cursor.fetchone()[0]
    
    return {
        "daily_limit": limit,
        "used_seconds": used_seconds,
        "remaining_seconds": max(0, limit - used_seconds),
        "total_voices": total_voices
    }

async def check_daily_limit(pool: sqlite3.Connection, user_id: int, duration: int = 0):
    """Kunlik limitni tekshirish funksiyasi (Eski kod bilan moslik uchun)."""
    cursor = pool.cursor()
    cursor.execute("SELECT daily_voice_limit_seconds FROM users WHERE user_id = ?", (user_id,))
    res = cursor.fetchone()
    limit = res[0] if res else 300
    
    today_start = datetime.now().strftime("%Y-%m-%d") + "T00:00:00"
    cursor.execute("SELECT SUM(duration) FROM voice_logs WHERE user_id = ? AND timestamp >= ?", (user_id, today_start))
    used = cursor.fetchone()[0]
    used_seconds = used if used else 0
    
    is_allowed = (used_seconds + duration) <= limit
    remaining = max(0, limit - used_seconds)
    return is_allowed, remaining

async def update_usage(pool: sqlite3.Connection, user_id: int, duration: int):
    """Foydalanilgan vaqtni logga yozish (Eski kod bilan moslik uchun)."""
    cursor = pool.cursor()
    timestamp = datetime.now().isoformat()
    cursor.execute("INSERT INTO voice_logs (user_id, duration, timestamp) VALUES (?, ?, ?)", (user_id, duration, timestamp))
    pool.commit()

async def save_transcription(pool: sqlite3.Connection, user_id: int, file_id: str, text: str, file_type: str):
    """Transkripsiya matnini vaqtincha saqlash logi."""
    cursor = pool.cursor()
    try:
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS transcriptions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                file_id TEXT,
                text TEXT,
                file_type TEXT,
                created_at TEXT
            )
        ''')
        created_at = datetime.now().isoformat()
        cursor.execute(
            "INSERT INTO transcriptions (user_id, file_id, text, file_type, created_at) VALUES (?, ?, ?, ?, ?)",
            (user_id, file_id, text, file_type, created_at)
        )
        pool.commit()
    except Exception:
        pass

async def get_global_stats(pool: sqlite3.Connection) -> dict:
    """Admin panel uchun umumiy bazaviy statistikani olish (SQLite versiya)."""
    cursor = pool.cursor()
    
    # Jami foydalanuvchilar soni
    cursor.execute("SELECT COUNT(user_id) FROM users")
    total_users = cursor.fetchone()[0] or 0
    
    # Jami yuborilgan ovozlar va umumiy vaqt
    cursor.execute("SELECT COUNT(id), SUM(duration) FROM voice_logs")
    res = cursor.fetchone()
    total_voices = res[0] or 0
    total_duration = res[1] or 0
    
    return {
        "total_users": total_users,
        "total_voices": total_voices,
        "total_duration_seconds": total_duration
    }

async def set_premium(pool: sqlite3.Connection, user_id: int, limit_seconds: int = 3600):
    """Foydalanuvchining kunlik limitini oshirish (Premium qilish)."""
    cursor = pool.cursor()
    cursor.execute("UPDATE users SET daily_voice_limit_seconds = ? WHERE user_id = ?", (limit_seconds, user_id))
    pool.commit()

async def get_all_user_ids(pool: sqlite3.Connection) -> list[int]:
    """Reklama yuborish uchun barcha user ID'larini olish."""
    cursor = pool.cursor()
    cursor.execute("SELECT user_id FROM users")
    return [row[0] for row in cursor.fetchall()]