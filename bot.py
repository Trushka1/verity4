import logging
import os

from telegram.ext import Application, MessageHandler, filters



async def receive_text(update, context):
    await update.message.reply_text("Привет! Это финансовый калькулятор.")


def build_app(token):
    app = Application.builder().token(token).build()
    app.add_handler(MessageHandler(filters.ChatType.PRIVATE & filters.TEXT, receive_text))
    return app


def main():
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        try:
            from bot_token import TOKEN
        except ModuleNotFoundError:
            raise SystemExit("Задайте TELEGRAM_BOT_TOKEN перед запуском.") from None
        token = TOKEN
    logging.basicConfig(level=logging.WARNING)
    # адреса запросов Telegram содержат токен, поэтому не выводим сообщения HTTP-клиента
    logging.getLogger("httpx").setLevel(logging.WARNING)
    build_app(token).run_polling(allowed_updates=["message"])


if __name__ == "__main__":
    main()
