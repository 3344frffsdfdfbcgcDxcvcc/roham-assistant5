import os
import aiosqlite
from cryptography.fernet import Fernet
from datetime import datetime

DB_NAME = os.getenv("ROHAM_DB_PATH", os.path.expanduser("~/roham_memory.db"))
KEY_FILE = os.getenv("ROHAM_KEY_FILE", os.path.expanduser("~/secret.key"))


def encrypt(text):
    with open(KEY_FILE, "rb") as f:
        key = f.read()
    return Fernet(key).encrypt(text.encode()).decode()


def decrypt(text):
    with open(KEY_FILE, "rb") as f:
        key = f.read()
    return Fernet(key).decrypt(text.encode()).decode()


async def init_db():
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        await db.commit()


async def save_message(user_id, role, content):
    encrypted = encrypt(content)

    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("""
            INSERT INTO messages (user_id, role, content, created_at)
            VALUES (?, ?, ?, ?)
        """, (str(user_id), role, encrypted, datetime.now().isoformat()))
        await db.commit()


async def get_history(user_id, limit=12):
    async with aiosqlite.connect(DB_NAME) as db:
        cursor = await db.execute("""
            SELECT role, content FROM messages
            WHERE user_id = ?
            ORDER BY id DESC LIMIT ?
        """, (str(user_id), limit))
        rows = await cursor.fetchall()

    rows.reverse()

    return [
        {"role": role, "content": decrypt(content)}
        for role, content in rows
    ]


async def clear_history(user_id):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute(
            "DELETE FROM messages WHERE user_id = ?",
            (str(user_id),)
        )
        await db.commit()
