from __future__ import annotations
import sqlite3
from bot.config import config

async def create_pool():
    # SQLite uchun pool shart emas, shunchaki ulanish obyektini qaytaramiz
    conn = sqlite3.connect("voice_bot.db")
    return conn

async def init_tables(pool):
    cursor = pool.cursor()
    # Foydalanuvchilar jadvali
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            full_name TEXT,
            created_at TEXT,
            daily_voice_limit_seconds INTEGER DEFAULT 300
        )
    ''')
    # Tranzaksiyalar/Loglar jadvali (agar kodda bo'lsa)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS voice_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            duration INTEGER,
            timestamp TEXT
        )
    ''')
    pool.commit()

async def close_pool(pool):
    pool.close()