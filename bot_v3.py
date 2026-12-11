import os
import asyncio
import sqlite3
from aiogram import Bot, Dispatcher
from aiogram.types import Message, FSInputFile
import os, threading
from flask import Flask
app = Flask(__name__)
@app.route('/')
def home():
    return "Bot is alive!"
def run_web():
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
threading.Thread(target=run_web, daemon=True).start()
TOKEN = "8607218008:AAG3PAfBi-ik1xbSLn5el8xB3yHVaIOKsNA"
OWNER_ID = 919451115
BASE_DIR = "archive_v3"
os.makedirs(BASE_DIR, exist_ok=True)

db = sqlite3.connect(os.path.join(BASE_DIR, "archive.db"))
cur = db.cursor()
cur.execute("CREATE TABLE IF NOT EXISTS messages (id INTEGER PRIMARY KEY AUTOINCREMENT, message_id INTEGER, chat_id INTEGER, chat_title TEXT, user_id INTEGER, user_name TEXT, username TEXT, date TEXT, type TEXT, text TEXT, file_path TEXT)")
db.commit()

bot = Bot(token=TOKEN)
dp = Dispatcher()

def save_to_db(message: Message, type_: str, text: str = "", file_path: str = ""):
    cur.execute("INSERT INTO messages (message_id, chat_id, chat_title, user_id, user_name, username, date, type, text, file_path) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", (message.message_id, message.chat.id, message.chat.title or "private", message.from_user.id if message.from_user else 0, message.from_user.full_name if message.from_user else "unknown", message.from_user.username if message.from_user else "", message.date.strftime("%Y-%m-%d %H:%M:%S"), type_, text, file_path))
    db.commit()

async def notify_owner(message: Message, type_: str, text: str = "", file_path: str = ""):
    if message.chat.id == OWNER_ID:
        return
    header = f"Novoe v chate: {message.chat.title or message.chat.id} | Ot: {message.from_user.full_name} | Tip: {type_}"
    try:
        if file_path and os.path.exists(file_path):
            await bot.send_document(OWNER_ID, FSInputFile(file_path), caption=f"{header}\n\n{text}")
        else:
            await bot.send_message(OWNER_ID, f"{header}\n\n{text}")
    except Exception as e:
        print(f"Ne smog otpravit: {e}")

@dp.message()
async def save_all(message: Message):
    if message.text == "/history" and message.from_user.id == OWNER_ID:
        cur.execute("SELECT date, user_name, type, text FROM messages ORDER BY id DESC LIMIT 20")
        rows = cur.fetchall()
        answer = "Poslednie 20:\n\n"
        for r in rows:
            answer += f"[{r[0]}] {r[1]} ({r[2]}): {r[3][:100]}\n"
        await message.answer(answer)
        return
    chat_folder = os.path.join(BASE_DIR, str(message.chat.id))
    os.makedirs(chat_folder, exist_ok=True)
    if message.text or message.caption:
        txt = message.text or message.caption
        save_to_db(message, "text", txt)
        await notify_owner(message, "text", txt)
    if message.photo:
        photo = message.photo[-1]
        file = await bot.get_file(photo.file_id)
        path = os.path.join(chat_folder, f"{message.message_id}_photo.jpg")
        await bot.download_file(file.file_path, path)
        save_to_db(message, "photo", message.caption or "", path)
        await notify_owner(message, "photo", message.caption or "", path)
    if message.video:
        file = await bot.get_file(message.video.file_id)
        path = os.path.join(chat_folder, f"{message.message_id}_video.mp4")
        await bot.download_file(file.file_path, path)
        save_to_db(message, "video", message.caption or "", path)
        await notify_owner(message, "video", message.caption or "", path)

async def main():
    print("Bot v3 zapushen...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())

@dp.business_message()
async def save_business(message: Message):
    txt = message.text or message.caption or ""
    print(f"SECRETARY: ot {message.from_user.full_name}: {txt}")
    save_to_db(message, "business_private", txt)
    await bot.send_message(OWNER_ID, f"SECRETARY | V lichku tebe napisal {message.from_user.full_name} (@{message.from_user.username}):\n\n{txt}")

@dp.business_connection()
async def business_connect(event):
    print(f"Business podklyuchen: {event}")
