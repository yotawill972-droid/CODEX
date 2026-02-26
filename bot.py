from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    ApplicationBuilder, CommandHandler, CallbackQueryHandler, ContextTypes
)
import sqlite3
from datetime import datetime, timedelta

# ================= CONFIG =================
BOT_TOKEN = "TON_TOKEN_ICI"
ADMIN_IDS = [123456789]  # remplace par ton ID Telegram numérique
SUB_PRICE = 2000
SUB_DURATION_DAYS = 30

MOMO_NUMBER = "654562061"
OM_NUMBER = "699603657"
PAYPAL_LINK = "https://www.paypal.me/tonlien"

# ================= DATABASE =================
conn = sqlite3.connect("bot.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    telegram_id INTEGER PRIMARY KEY,
    username TEXT,
    is_premium INTEGER DEFAULT 0,
    expiration_date TEXT
)
""")
conn.commit()

def create_user(user_id, username):
    cursor.execute(
        "INSERT OR IGNORE INTO users VALUES (?, ?, 0, NULL)",
        (user_id, username)
    )
    conn.commit()

def get_user(user_id):
    cursor.execute("SELECT * FROM users WHERE telegram_id=?", (user_id,))
    return cursor.fetchone()

def activate_subscription(user_id):
    expiration = datetime.now() + timedelta(days=SUB_DURATION_DAYS)
    cursor.execute(
        "UPDATE users SET is_premium=1, expiration_date=? WHERE telegram_id=?",
        (expiration.isoformat(), user_id)
    )
    conn.commit()

def check_subscription(user):
    if not user or user[2] == 0 or not user[3]:
        return False
    expiration = datetime.fromisoformat(user[3])
    if expiration < datetime.now():
        cursor.execute(
            "UPDATE users SET is_premium=0 WHERE telegram_id=?",
            (user[0],)
        )
        conn.commit()
        return False
    return True

# ================= CATALOG =================
CATALOG = [
    {
        "title": "Video Test",
        "file_id": "MET_TON_FILE_ID_ICI"
    }
]

# ================= KEYBOARDS =================
def main_menu():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🎬 Catalogue", callback_data="catalog")],
        [InlineKeyboardButton("💳 S'abonner", callback_data="subscribe")]
    ])

def payment_menu():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📲 MoMo / OM", callback_data="pay_mobile")],
        [InlineKeyboardButton("💰 PayPal", callback_data="pay_paypal")]
    ])

# ================= BOT FUNCTIONS =================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    create_user(user.id, user.username)
    await update.message.reply_text(
        "🎥 Bienvenue sur le Bot\n"
        "Abonnement : 2000 FCFA / mois",
        reply_markup=main_menu()
    )

async def buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    user = get_user(user_id)

    if query.data == "subscribe":
        await query.edit_message_text(
            "Choisis un moyen de paiement 👇",
            reply_markup=payment_menu()
        )

    elif query.data == "pay_mobile":
        await query.edit_message_text(
            f"📲 Paiement Mobile Money / Orange Money\n\n"
            f"MoMo : {MOMO_NUMBER}\n"
            f"OM : {OM_NUMBER}\n\n"
            "Après paiement, contacte l'admin."
        )

    elif query.data == "pay_paypal":
        await query.edit_message_text(
            f"💰 PayPal\n\n"
            f"Paye ici : {PAYPAL_LINK}\n\n"
            "Après paiement, contacte l'admin."
        )

    elif query.data == "catalog":
        if not check_subscription(user):
            await query.edit_message_text("⛔ Abonnement requis.")
            return
        video = CATALOG[0]
        await context.bot.send_video(
            chat_id=query.message.chat.id,
            video=video["file_id"],
            caption="🎬 Voici ta vidéo"
        )

async def approve(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS:
        return
    try:
        user_id = int(context.args[0])
        activate_subscription(user_id)
        await update.message.reply_text("✅ Abonnement activé.")
        await context.bot.send_message(user_id, "🎉 Ton abonnement est actif !")
    except:
        await update.message.reply_text("Usage : /approve USER_ID")

# ================= MAIN =================
def main():
    app = ApplicationBuilder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("approve", approve))
    app.add_handler(CallbackQueryHandler(buttons))

    app.run_polling()

if __name__ == "__main__":
    main()