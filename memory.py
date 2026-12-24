import os
import asyncio
import requests
from datetime import datetime, timedelta, timezone
from cryptography.fernet import Fernet

SUPABASE_URL = os.getenv("SUPABASE_URL", "").rstrip("/")
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "")
MEMORY_HOURS = int(os.getenv("ROHAM_MEMORY_HOURS", "168"))

def encrypt(text):
    key = os.getenv("ROHAM_FERNET_KEY")
    if not key:
        with open(os.path.expanduser("~/secret.key"), "rb") as f:
            key = f.read().decode().strip()
    return Fernet(key.encode()).encrypt(text.encode()).decode()

def decrypt(text):
    key = os.getenv("ROHAM_FERNET_KEY")
    if not key:
        with open(os.path.expanduser("~/secret.key"), "rb") as f:
            key = f.read().decode().strip()
    return Fernet(key.encode()).decrypt(text.encode()).decode()

def headers():
    if not SUPABASE_URL or not SUPABASE_KEY:
        raise RuntimeError("Supabase environment variables are missing")
    return {
        "apikey": SUPABASE_KEY,
        "Authorization": "Bearer " + SUPABASE_KEY,
        "Content-Type": "application/json"
    }

def cleanup_sync():
    cutoff = (
        datetime.now(timezone.utc) -
        timedelta(hours=MEMORY_HOURS)
    ).isoformat()

    response = requests.delete(
        SUPABASE_URL + "/rest/v1/messages",
        headers=headers(),
        params={"created_at": "lt." + cutoff},
        timeout=30
    )
    response.raise_for_status()

async def init_db():
    await asyncio.to_thread(cleanup_sync)

async def save_message(user_id, role, content):
    encrypted = encrypt(content)

    def save():
        response = requests.post(
            SUPABASE_URL + "/rest/v1/messages",
            headers={**headers(), "Prefer": "return=minimal"},
            json={
                "user_id": str(user_id),
                "role": role,
                "content": encrypted
            },
            timeout=30
        )
        response.raise_for_status()
        cleanup_sync()

    await asyncio.to_thread(save)

async def get_history(user_id, limit=12):
    def fetch():
        cutoff = (
            datetime.now(timezone.utc) -
            timedelta(hours=MEMORY_HOURS)
        ).isoformat()

        response = requests.get(
            SUPABASE_URL + "/rest/v1/messages",
            headers=headers(),
            params={
                "select": "role,content",
                "user_id": "eq." + str(user_id),
                "created_at": "gte." + cutoff,
                "order": "id.desc",
                "limit": str(limit)
            },
            timeout=30
        )
        response.raise_for_status()
        return response.json()

    rows = await asyncio.to_thread(fetch)
    rows.reverse()

    return [
        {"role": row["role"], "content": decrypt(row["content"])}
        for row in rows
    ]

async def clear_history(user_id):
    def clear():
        response = requests.delete(
            SUPABASE_URL + "/rest/v1/messages",
            headers=headers(),
            params={"user_id": "eq." + str(user_id)},
            timeout=30
        )
        response.raise_for_status()

    await asyncio.to_thread(clear)
