# СЕКРЕТАРЬ - 127 строк
# Что умеет:
# - сохраняет текст, фото, видео, голосовые, кружочки, файлы
# - одноразовые фото/видео: присылает ⚠️ СРОЧНО!
# - если ты Ответишь на одноразовое в чате с клиентом -
#   бот сохранит это в /history этого клиента
# - /archive - список клиентов
# - /history ID - переписка
# Как ставить: удалить всё в main.py, вставить этот файл целиком
# Потом Render -> Manual Deploy
# Потом Telegram -> Бизнес -> Чат-боты -> удалить и добавить заново
import os,json,threading
from http.server import BaseHTTPRequestHandler,HTTPServer
from datetime import datetime
from telegram import Update
from telegram.ext import Application,CommandHandler,ContextTypes,MessageHandler,filters,BusinessConnectionHandler
BOT_TOKEN=os.environ.get("BOT_TOKEN","8607218008:AAG3PAfBi-ik1xbSLn5el8xB3yHVaIOKsNA")
ADMIN_ID=919451115
FILE="archive.json"
if os.path.exists(FILE):
    try:
        with open(FILE,encoding="utf-8") as f: archive=json.load(f)
    except: archive={}
else: archive={}
view_once_map={}
def save():
    with open(FILE,"w",encoding="utf-8") as f: json.dump(archive,f,ensure_ascii=False,indent=2)
def keep_alive():
    port=int(os.environ.get("PORT",10000))
    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200);self.end_headers();self.wfile.write(b"alive")
        def log_message(self,*a): pass
    HTTPServer(("0.0.0.0",port),H).serve_forever()
threading.Thread(target=keep_alive,daemon=True).start()
async def business_conn(update,context):
    c=update.business_connection
    print(f"BUSINESS enabled={c.is_enabled}",flush=True)
    try: await context.bot.send_message(ADMIN_ID,f"🔌 Бизнес: {'ВКЛЮЧЕНО ✅' if c.is_enabled else 'ВЫКЛЮЧЕНО ❌'}")
    except: pass
async def business_save(update,context):
    msg=update.business_message or update.edited_business_message
    if not msg: return
    chat=msg.chat;cid=str(chat.id);name=chat.first_name or "Клиент"
    time=datetime.now().strftime("%d.%m %H:%M")
    sender="ТЫ" if msg.from_user and msg.from_user.id==ADMIN_ID else name
    caption=msg.caption or ""
    if cid not in archive: archive[cid]={"name":name,"messages":[]}
    if msg.from_user and msg.from_user.id==ADMIN_ID and msg.reply_to_message:
        oid=msg.reply_to_message.message_id
        if oid in view_once_map:
            tcid=view_once_map[oid];tname=archive.get(tcid,{}).get("name",name)
            rtext=msg.text or msg.caption or ""
            label=None
            try:
                if msg.reply_to_message.photo:
                    await context.bot.get_file(msg.reply_to_message.photo[-1].file_id)
                    await context.bot.send_photo(ADMIN_ID,msg.reply_to_message.photo[-1].file_id,caption=f"📷 Сохранено через ответ от {tname}")
                    label="📷 Фото (одноразовое, сохранено через твой ответ)"
                elif msg.reply_to_message.video:
                    await context.bot.get_file(msg.reply_to_message.video.file_id)
                    await context.bot.send_video(ADMIN_ID,msg.reply_to_message.video.file_id,caption=f"🎥 Сохранено через ответ от {tname}")
                    label="🎥 Видео (одноразовое, сохранено через твой ответ)"
            except: pass
            if not label: label=f"📷 Одноразовое просмотрено, твой ответ: {rtext}"
            archive[tcid]["messages"].append(f"{time} - ТЫ (ответ на одноразовое): {label}")
            if rtext and label.startswith("📷 Фото"): archive[tcid]["messages"].append(f"{time} - ТЫ: {rtext}")
            save();print(f"SAVED VIA REPLY {tname}: {label}",flush=True);return
    if msg.text: text,kind=msg.text,"text"
    elif msg.photo: text,kind=f"📷 Фото {caption}","photo"
    elif msg.video: text,kind=f"🎥 Видео {caption}","video"
    elif msg.video_note: text,kind="⭕ Кружочек","video_note"
    elif msg.voice: text,kind=f"🎤 Голосовое {msg.voice.duration} сек.","voice"
    elif msg.audio: text,kind=f"🎵 Аудио {caption}","audio"
    elif msg.document: text,kind=f"📄 Файл: {msg.document.file_name or ''} {caption}","document"
    elif msg.sticker: text,kind=f"😀 Стикер {msg.sticker.emoji or ''}","sticker"
    else: text,kind=f"[медиа] {caption}","other"
    archive[cid]["messages"].append(f"{time} - {sender}: {text}")
    archive[cid]["messages"]=archive[cid]["messages"][-200:];save()
    print(f"SAVED {name}: {text}",flush=True)
    try:
        if kind=="photo":
            try:
                await context.bot.get_file(msg.photo[-1].file_id)
                await context.bot.send_photo(ADMIN_ID,msg.photo[-1].file_id,caption=f"📷 Фото от {name}\n{caption}")
            except:
                view_once_map[msg.message_id]=cid
                await context.bot.send_message(ADMIN_ID,f"⚠️⚠️ СРОЧНО! {name} прислал ОДНОРАЗОВОЕ ФОТО!\nБот его сохранить НЕ МОЖЕТ.\nОткрой чат с {name} САМ и Ответь на него, тогда сохраню.\nПодпись: {caption}")
        elif kind=="video":
            try:
                await context.bot.get_file(msg.video.file_id)
                await context.bot.send_video(ADMIN_ID,msg.video.file_id,caption=f"🎥 Видео от {name}\n{caption}")
            except:
                view_once_map[msg.message_id]=cid
                await context.bot.send_message(ADMIN_ID,f"⚠️⚠️ СРОЧНО! {name} прислал ОДНОРАЗОВОЕ ВИДЕО!\nБот его сохранить НЕ МОЖЕТ.\nОткрой чат с {name} САМ и Ответь на него, тогда сохраню.")
        elif kind=="video_note": await context.bot.send_video_note(ADMIN_ID,msg.video_note.file_id)
        elif kind=="voice": await context.bot.send_voice(ADMIN_ID,msg.voice.file_id,caption=f"🎤 Голосовое от {name}")
        elif kind=="document": await context.bot.send_document(ADMIN_ID,msg.document.file_id,caption=f"📄 Файл от {name}")
        elif kind in ("audio","sticker","other"): await context.bot.send_message(ADMIN_ID,f"📥 От {name}: {text}")
    except Exception as e: print(f"Forward error: {e}",flush=True)
async def start(update,context):
    if update.effective_user.id!=ADMIN_ID: return
    await update.message.reply_text("Секретарь включён ✅\n/archive - клиенты")
async def archive_cmd(update,context):
    if update.effective_user.id!=ADMIN_ID: return
    if not archive: await update.message.reply_text("Пока никто не писал.");return
    t="📦 Клиенты:\n\n"
    for cid,d in archive.items(): t+=f"👤 {d['name']} - {len(d['messages'])} сообщ. (ID: {cid})\n"
    t+="\n/history ID";await update.message.reply_text(t)
async def history_cmd(update,context):
    if update.effective_user.id!=ADMIN_ID: return
    if not context.args: await update.message.reply_text("Напиши: /history ID");return
    cid=context.args[0]
    if cid not in archive: await update.message.reply_text("Нет такого");return
    msgs=archive[cid]["messages"][-30:]
    await update.message.reply_text(f"Переписка с {archive[cid]['name']}:\n\n"+"\n".join(msgs))
if __name__=="__main__":
    app=Application.builder().token(BOT_TOKEN).build()
    app.add_handler(BusinessConnectionHandler(business_conn))
    app.add_handler(MessageHandler(filters.UpdateType.BUSINESS_MESSAGE,business_save))
    app.add_handler(MessageHandler(filters.UpdateType.EDITED_BUSINESS_MESSAGE,business_save))
    app.add_handler(CommandHandler("start",start))
    app.add_handler(CommandHandler("archive",archive_cmd))
    app.add_handler(CommandHandler("history",history_cmd))
    print("Secretary PTB started...",flush=True)
    app.run_polling(allowed_updates=Update.ALL_TYPES)
