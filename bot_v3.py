import os, json, threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from datetime import datetime
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters, BusinessConnectionHandler

BOT_TOKEN = os.environ.get("BOT_TOKEN", "8607218008:AAG3PAfBi-ik1xbSLn5el8xB3yHVaIOKsNA")
ADMIN_ID = 919451115  # <-- ТВОЙ ID, проверь!
FILE = "archive.json"

if os.path.exists(FILE):
    try:
        with open(FILE, "r", encoding="utf-8") as f:
            archive = json.load(f)
    except:
        archive = {}
else:
    archive = {}

def save():
    with open(FILE, "w", encoding="utf-8") as f:
        json.dump(archive, f, ensure_ascii=False, indent=2)

def keep_alive():
    port = int(os.environ.get("PORT", 10000))
    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200); self.end_headers(); self.wfile.write(b"alive")
        def log_message(self, *a): pass
    HTTPServer(("0.0.0.0", port), H).serve_forever()
threading.Thread(target=keep_alive, daemon=True).start()

async def business_conn(update: Update, context: ContextTypes.DEFAULT_TYPE):
    conn = update.business_connection
    print(f"BUSINESS CONNECTION enabled={conn.is_enabled}", flush=True)
    try:
        await context.bot.send_message(ADMIN_ID, f"🔌 Бизнес-подключение: {'ВКЛЮЧЕНО ✅' if conn.is_enabled else 'ВЫКЛЮЧЕНО ❌'}")
    except: pass

async def business_save(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.business_message or update.edited_business_message
    if not msg:
        print(f"BUSINESS handler called but no msg: {update.to_dict()}", flush=True)
        return
    chat = msg.chat
    cid = str(chat.id)
    name = chat.first_name or "Клиент"
    time = datetime.now().strftime("%d.%m %H:%M")
    sender = "ТЫ" if msg.from_user and msg.from_user.id == ADMIN_ID else name
    caption = msg.caption or ""

    if msg.text:
        text, kind = msg.text, "text"
    elif msg.photo:
        text, kind = f"📷 Фото {caption}", "photo"
    elif msg.video:
        text, kind = f"🎥 Видео {caption}", "video"
    elif msg.video_note:
        text, kind = "⭕ Кружочек", "video_note"
    elif msg.voice:
        text, kind = f"🎤 Голосовое {msg.voice.duration} сек.", "voice"
    elif msg.audio:
        text, kind = f"🎵 Аудио {caption}", "audio"
    elif msg.document:
        text, kind = f"📄 Файл: {msg.document.file_name or ''} {caption}", "document"
    elif msg.sticker:
        text, kind = f"😀 Стикер {msg.sticker.emoji or ''}", "sticker"
    else:
        text, kind = f"[медиа] {caption}", "other"

    if cid not in archive:
        archive[cid] = {"name": name, "messages": []}
    archive[cid]["messages"].append(f"{time} - {sender}: {text}")
    archive[cid]["messages"] = archive[cid]["messages"][-200:]
    save()
    print(f"SAVED {name}: {text}", flush=True)

    try:
        if kind == "photo":
            await context.bot.send_photo(ADMIN_ID, msg.photo[-1].file_id, caption=f"📷 Фото от {name}\n{caption}")
        elif kind == "video":
            await context.bot.send_video(ADMIN_ID, msg.video.file_id, caption=f"🎥 Видео от {name}\n{caption}")
        elif kind == "video_note":
            await context.bot.send_video_note(ADMIN_ID, msg.video_note.file_id)
        elif kind == "voice":
            await context.bot.send_voice(ADMIN_ID, msg.voice.file_id, caption=f"🎤 Голосовое от {name}")
        elif kind == "document":
            await context.bot.send_document(ADMIN_ID, msg.document.file_id, caption=f"📄 Файл от {name}")
        elif kind in ("audio", "sticker", "other"):
            await context.bot.send_message(ADMIN_ID, f"📥 От {name}: {text}")
    except Exception as e:
        print(f"Forward error: {e}", flush=True)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID: return
    await update.message.reply_text("Секретарь включён ✅\n/archive - клиенты")

async def archive_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID: return
    if not archive:
        await update.message.reply_text("Пока никто не писал."); return
    t = "📦 Клиенты:\n\n"
    for cid, d in archive.items():
        t += f"👤 {d['name']} - {len(d['messages'])} сообщ. (ID: {cid})\n"
    t += "\n/history ID"
    await update.message.reply_text(t)

async def history_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID: return
    if not context.args:
        await update.message.reply_text("Напиши: /history ID"); return
    cid = context.args[0]
    if cid not in archive:
        await update.message.reply_text("Нет такого"); return
    msgs = archive[cid]["messages"][-30:]
    await update.message.reply_text(f"Переписка с {archive[cid]['name']}:\n\n" + "\n".join(msgs))

if __name__ == "__main__":
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(BusinessConnectionHandler(business_conn))
    app.add_handler(MessageHandler(filters.UpdateType.BUSINESS_MESSAGE, business_save))
    app.add_handler(MessageHandler(filters.UpdateType.EDITED_BUSINESS_MESSAGE, business_save))
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("archive", archive_cmd))
    app.add_handler(CommandHandler("history", history_cmd))
    print("Secretary PTB started...", flush=True)
    app.run_polling(allowed_updates=Update.ALL_TYPES)
