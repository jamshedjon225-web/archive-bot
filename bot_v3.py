import os, json, threading
from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer
import telebot

# ===== ВСТАВЬ СЮДА =====
BOT_TOKEN = os.environ.get("BOT_TOKEN", "8607218008:AAG3PAfBi-ik1xbSLn5el8xB3yHVaIOKsNA")
ADMIN_ID = 919451115  # твой ID, узнается у @userinfobot
# ========================

bot = telebot.TeleBot(BOT_TOKEN)
FILE = "archive.json"

# Загрузка архива из файла, чтобы не терялся
if os.path.exists(FILE):
    with open(FILE, "r", encoding="utf-8") as f:
        try:
            archive = json.load(f)
        except:
            archive = {}
else:
    archive = {}

def save():
    with open(FILE, "w", encoding="utf-8") as f:
        json.dump(archive, f, ensure_ascii=False, indent=2)

# ===== ЗАГЛУШКА ДЛЯ RENDER =====
def keep_alive():
    port = int(os.environ.get("PORT", 10000))
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"Bot is alive")
        def log_message(self, *args):
            pass
    HTTPServer(("0.0.0.0", port), Handler).serve_forever()
threading.Thread(target=keep_alive, daemon=True).start()

# ===== БИЗНЕС-СООБЩЕНИЯ - СЕКРЕТАРЬ =====
@bot.business_message_handler()
def business_save(message):
    # message.chat - это клиент, message.from_user - кто писал
    chat_id = str(message.chat.id)
    name = message.from_user.first_name if message.from_user else "Клиент"
    text = message.text or f"[{message.content_type}]"
    time = datetime.now().strftime("%d.%m %H:%M")

    if chat_id not in archive:
        archive[chat_id] = {"name": name, "messages": []}
    
    archive[chat_id]["name"] = name
    archive[chat_id]["messages"].append(f"{time} - {name}: {text}")
    # храним последние 200 сообщений по клиенту
    archive[chat_id]["messages"] = archive[chat_id]["messages"][-200:]
    save()
    print(f"Сохранено от {name}: {text}")

# ===== ТВОИ КОМАНДЫ - ТОЛЬКО ТЕБЕ =====
@bot.message_handler(commands=['start'])
def start(message):
    if message.from_user.id != ADMIN_ID:
        return
    bot.reply_to(message, "Секретарь включён ✅\n\n/archive - список клиентов\n/archive_@имя - не надо, просто /archive и выбери\n/clear - очистить всё")

@bot.message_handler(commands=['archive'])
def show_clients(message):
    if message.from_user.id != ADMIN_ID:
        return
    if not archive:
        bot.reply_to(message, "Пока никто не писал.")
        return
    text = "📦 Клиенты:\n\n"
    for cid, data in archive.items():
        text += f"👤 {data['name']} - {len(data['messages'])} сообщ. (ID: {cid})\n"
    text += "\nЧтобы посмотреть переписку, напиши:\n/history ID"
    bot.reply_to(message, text)

@bot.message_handler(commands=['history'])
def history(message):
    if message.from_user.id != ADMIN_ID:
        return
    parts = message.text.split()
    if len(parts) < 2:
        bot.reply_to(message, "Напиши так: /history ID\nID есть в /archive")
        return
    cid = parts[1]
    if cid not in archive:
        bot.reply_to(message, "Такого клиента нет.")
        return
    msgs = archive[cid]["messages"][-30:]
    text = f"Переписка с {archive[cid]['name']}:\n\n" + "\n".join(msgs)
    bot.reply_to(message, text)

if __name__ == "__main__":
    print("Secretary started...")
    bot.infinity_polling()
