import os, json, threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from datetime import datetime
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes, TypeHandler

BOT_TOKEN = os.environ.get("BOT_TOKEN", "8607218008:AAG3PAfBi-ik1xbSLn5el8xB3yHVaIOKsNA")
ADMIN_ID = 919451115  # <-- ТВОЙ ID из @userinfobot, ОБЯЗАТЕЛЬНО поменяй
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

# === СОХРАНЕНИЕ ===
async def business_save(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.business_message or update.edited_business_message
    if not msg:
        return
    chat = msg.chat
    cid = str(chat.id)
    name = chat.first_name or "Клиент"
    text = msg.text or "[медиа]"
    sender = "ТЫ" if msg.from_user and msg.from_user.id == ADMIN_ID else name
    time = datetime.now().strftime("%d.%m %H:%M")

    if cid not in archive:
        archive[cid] = {"name": name, "messages": []}
    archive[cid]["messages"].append(f"{time} - {sender}: {text}")
    archive[cid]["messages"] = archive[cid]["messages"][-200:]
    save()
    print(f"SAVED {name}: {text}", flush=True)
    try:
        await context.bot.send_message(ADMIN_ID, f"📥 Увидел сообщение от {name}: {text}")
    except:
        pass

# === ЛОВИМ ВСЕ ОБНОВЛЕНИЯ ===
async def log_all(update: Update, context: ContextTypes.DEFAULT_TYPE):
    print(f"UPDATE ПРИШЁЛ: {update.to_dict()}", flush=True)
    await business_save(update, context)

# === КОМАНДЫ ===
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID: return
    await update.message.reply_text("Секретарь включён ✅\n/archive - клиенты\n/history ID - переписка")

async def archive_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID: return
    if not archive:
        await update.message.reply_text("Пока никто не писал.")
        return
    t = "📦 Клиенты:\n\n"
    for cid, d in archive.items():
        t += f"👤 {d['name']} - {len(d['messages'])} сообщ. (ID: {cid})\n"
    t += "\n/history ID - посмотреть переписку"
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

# === ЗАПУСК - САМЫЙ НИЗ ФАЙЛА ===
if __name__ == "__main__":
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(TypeHandler(Update, log_all), group=-1)
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("archive", archive_cmd))
    app.add_handler(CommandHandler("history", history_cmd))
    print("Secretary PTB started...", flush=True)
    app.run_polling(allowed_updates=Update.ALL_TYPES)
