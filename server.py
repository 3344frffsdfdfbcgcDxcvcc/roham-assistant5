import os
import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, HTTPException
import bale
import memory
import bot as assistant


@asynccontextmanager
async def lifespan(app: FastAPI):
    await assistant.bot.__aenter__()
    await memory.init_db()
    yield
    await assistant.bot.close()


app = FastAPI(lifespan=lifespan)


@app.get("/")
async def home():
    return {"status": "Roham Assistant is online"}


@app.post("/webhook")
async def webhook(request: Request):
    data = await request.json()

    update = bale.Update.from_dict(data, assistant.bot)
    if update is None:
        raise HTTPException(status_code=400, detail="Invalid update")

    await assistant.bot.updater.process_update(update)
    return {"ok": True}
