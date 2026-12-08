import asyncio
import logging
import os
from decimal import Decimal

from telegram import ReplyKeyboardMarkup
from telegram.ext import Application, MessageHandler, filters

from finance import deposit, loan, money, read_calculation, read_decimal
from rates import RatesError, convert, currency_code, get_rates
from settings import get_currency, save_currency


HELP = (
    "Выберите кнопку или отправьте команду.\n"
    "/deposit 10000 12 12 — вклад\n"
    "/loan 120000 0 12 — кредит\n"
    "/convert 100 USD RUB — конвертация\n"
    "/currency EUR — сохранить валюту"
)

KEYBOARD = ReplyKeyboardMarkup(
    [["Вклад", "Кредит"], ["Конвертация", "Валюта"]],
    resize_keyboard=True,
)

ALIASES = {"вклад": "deposit", "кредит": "loan",
           "конвертация": "convert", "валюта": "currency"}


async def receive_text(update, context):
    words = update.message.text.split()
    action = words[0].lstrip("/").split("@")[0].lower() if words else ""
    action = ALIASES.get(action, action)
    try:
        answer = await asyncio.to_thread(make_answer, action, words[1:], update.effective_user.id)
    except (ValueError, RatesError) as error:
        answer = f"Ошибка: {error}"
    except OSError:
        answer = "Не удалось открыть или сохранить файл настроек."
    await update.message.reply_text(answer, reply_markup=KEYBOARD)


def make_answer(action, args, user_id):
    if action == "currency":
        if not args:
            return f"Текущая валюта: {get_currency(user_id)}. Для изменения: /currency EUR"
        if len(args) != 1:
            raise ValueError("Введите один код валюты.")
        currency = currency_code(args[0])
        save_currency(user_id, currency)
        return f"Валюта сохранена: {currency}."
    if action in ("deposit", "loan"):
        if not args:
            return f"/{action} 10000 12 12 — сумма, годовая ставка и срок в месяцах."
        return calculation_text(action, args, get_currency(user_id))
    if action == "convert":
        return conversion_text(args, user_id)
    return HELP


def calculation_text(action, args, currency):
    amount, rate, months = read_calculation(args, f"/{action} 10000 12 12")
    if action == "deposit":
        total, interest = deposit(amount, rate, months)
        return f"Итог: {money(total)} {currency}\nПроценты: {money(interest)} {currency}"
    payment, total, extra = loan(amount, rate, months)
    return (
        f"Платёж в месяц: {money(payment)} {currency}\n"
        f"Всего: {money(total)} {currency}\nПереплата: {money(extra)} {currency}"
    )


def conversion_text(args, user_id):
    if not args:
        return "Пример: /convert 100 USD RUB — перевести 100 долларов в рубли."
    if len(args) not in (2, 3):
        raise ValueError("Пример конвертации: /convert 100 USD RUB")
    amount = read_decimal(args[0], "Сумма", Decimal("0.01"), 10**12)
    source = currency_code(args[1])
    target = currency_code(args[2]) if len(args) == 3 else get_currency(user_id)
    date, prices = get_rates()
    total = convert(amount, source, target, prices)
    return f"{money(amount)} {source} ≈ {money(total)} {target}\nКурс Банка России на {date}"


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
