import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, HTTPException
import bale
import memory
import bot as assistant

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("roham-webhook")

@asynccontextmanager
async def lifespan(app: FastAPI):
    await assistant.bot.__aenter__()
    log.info("BALE BOT INITIALIZED")
    await memory.init_db()
    log.info("MEMORY INITIALIZED")
    yield
    await assistant.bot.close()

app = FastAPI(lifespan=lifespan)

@app.get("/")
async def home():
    return {"status": "Roham Assistant is online"}

@app.post("/webhook")
async def webhook(request: Request):
    data = await request.json()
    log.info("WEBHOOK RECEIVED: %s", list(data.keys()))

    update = bale.Update.from_dict(data, assistant.bot)
    if update is None:
        log.error("UPDATE PARSING FAILED")
        raise HTTPException(status_code=400, detail="Invalid update")

    log.info("UPDATE PARSED")
    await assistant.bot.updater.process_update(update)
    log.info("UPDATE PROCESSED")
    return {"ok": True}
