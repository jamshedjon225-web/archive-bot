import os
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
import telebot

# ===== 1. СЮДА ВСТАВЬ ТОКЕН =====
BOT_TOKEN = os.environ.get("BOT_TOKEN", "8607218008:AAG3PAfBi-ik1xbSLn5el8xB3yHVaIOKsNA")
# ===== 2. СЮДА ВСТАВЬ СВОЙ ID =====
ADMIN_ID = 919451115  # <- поменяй на свой Telegram ID, узнается у @userinfobot

bot = telebot.TeleBot(BOT_TOKEN)

# ===== ЗАГЛУШКА ДЛЯ RENDER - НЕ ТРОГАЙ =====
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
# ===== КОНЕЦ ЗАГЛУШКИ =====

# Архив - просто список в памяти
archive = []

@bot.message_handler(commands=['start'])
def start(message):
    bot.reply_to(message, "Привет! Я архив-бот. Перешли мне любое сообщение, фото, видео - я его сохраню.\n\nКоманды:\n/archive - показать что сохранено\n/clear - очистить архив")

@bot.message_handler(commands=['archive'])
def show_archive(message):
    if not archive:
        bot.reply_to(message, "Архив пока пустой.")
        return
    text = "📦 Архив:\n\n"
    for i, item in enumerate(archive[-20:], 1):
        text += f"{i}. {item}\n"
    bot.reply_to(message, text)

@bot.message_handler(commands=['clear'])
def clear(message):
    archive.clear()
    bot.reply_to(message, "Архив очищен ✅")

@bot.message_handler(content_types=['text', 'photo', 'video', 'document', 'voice', 'audio', 'sticker'])
def save_message(message):
    if message.text and message.text.startswith('/'):
        return
    if message.content_type == 'text':
        archive.append(f"📝 {message.from_user.first_name}: {message.text}")
    else:
        archive.append(f"📎 {message.from_user.first_name}: [{message.content_type}]")
    bot.reply_to(message, "Сохранено в архив ✅")

if __name__ == "__main__":
    print("Bot started...")
    bot.infinity_polling()
