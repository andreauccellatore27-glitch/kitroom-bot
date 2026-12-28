import os
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, MessageHandler,
    ConversationHandler, ContextTypes, filters
)

TOKEN = os.environ["BOT_TOKEN"]
ADMIN_CHAT_ID = int(os.environ["ADMIN_CHAT_ID"])

MENU, ITEM, SIZE, CUSTOM, PAYMENT = range(5)

MAIN_KEYBOARD = ReplyKeyboardMarkup(
    [
        ["🛒 Nuovo ordine", "💸 Listino & Spedizioni"],
        ["❓ Assistenza", "🔙 Menu"],
    ],
    resize_keyboard=True,
)

class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"OK")
    def log_message(self, format, *args):
        return

def start_health_server():
    port = int(os.environ.get("PORT", "10000"))
    server = HTTPServer(("0.0.0.0", port), HealthHandler)
    threading.Thread(target=server.serve_forever, daemon=True).start()

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "⚽ Benvenuto su **Kit Room**!\n"
        "Scegli un'opzione qui sotto per iniziare.",
        reply_markup=MAIN_KEYBOARD,
        parse_mode="Markdown",
    )
    return MENU

async def handle_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text

    if text == "💸 Listino & Spedizioni":
        await update.message.reply_text(
            "• Standard: 15€ | Retrò: 19€\n"
            "• Completino Standard: 20€ | Retrò: 23€\n"
            "• Nome/Numero: +3€ | Patch: 1,50€ cad.\n"
            "• Spedizione: 3€/pezzo (gratis da 3 pezzi in su)\n"
            "• Pagamenti: PayPal",
            reply_markup=MAIN_KEYBOARD,
        )
        return MENU

    if text == "❓ Assistenza":
        context.user_data["mode"] = "support"
        await update.message.reply_text("Scrivi pure la tua domanda, la inoltro allo staff.")
        return CUSTOM

    if text == "🛒 Nuovo ordine":
        context.user_data["mode"] = "order"
        await update.message.reply_text("Quale maglia o completino vuoi? (es. Milan 06/07 Retrò)")
        return ITEM

    return MENU

async def get_item(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["item"] = update.message.text
    await update.message.reply_text("Che taglia ti serve? (es. S, M, L, XL)")
    return SIZE

async def get_size(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["size"] = update.message.text
    await update.message.reply_text("Vuoi nome, numero o patch? (scrivi 'No' se nulla)")
    return CUSTOM

async def get_custom_or_support(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    tag = f"@{user.username}" if user.username else f"ID {user.id}"

    if context.user_data.get("mode") == "support":
        await context.bot.send_message(
            ADMIN_CHAT_ID,
            f"🆘 **Ticket da {tag}**:\n{update.message.text}",
            parse_mode="Markdown",
        )
        await update.message.reply_text("Messaggio inviato allo staff!", reply_markup=MAIN_KEYBOARD)
        return MENU

    context.user_data["custom"] = update.message.text
    await update.message.reply_text("Come preferisci pagare? (es. PayPal)")
    return PAYMENT

async def finish_order(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    tag = f"@{user.username}" if user.username else f"ID {user.id}"
    data = context.user_data

    riepilogo = (
        f"📦 **Nuovo ordine da {tag}**\n"
        f"• Articolo: {data.get('item')}\n"
        f"• Taglia: {data.get('size')}\n"
        f"• Extra: {data.get('custom')}\n"
        f"• Pagamento: {update.message.text}"
    )
    await context.bot.send_message(ADMIN_CHAT_ID, riepilogo, parse_mode="Markdown")
    await update.message.reply_text(
        "✅ Ordine inviato! Ti ricontattiamo appena possibile.",
        reply_markup=MAIN_KEYBOARD,
    )
    return MENU

def main():
    start_health_server()
    app = Application.builder().token(TOKEN).build()
    conv = ConversationHandler(
        entry_points=[CommandHandler("start", start)],
        states={
            MENU: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_menu)],
            ITEM: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_item)],
            SIZE: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_size)],
            CUSTOM: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_custom_or_support)],
            PAYMENT: [MessageHandler(filters.TEXT & ~filters.COMMAND, finish_order)],
        },
        fallbacks=[CommandHandler("start", start)],
    )
    app.add_handler(conv)
    app.run_polling()

if __name__ == "__main__":
    main()
