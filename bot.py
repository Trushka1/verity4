import asyncio
import logging
import os
from decimal import Decimal

from telegram.ext import Application, MessageHandler, filters

from finance import deposit, loan, money, read_calculation, read_decimal
from rates import RatesError, convert, currency_code, get_rates


HELP = (
    "Финансовый калькулятор\n"
    "/deposit 10000 12 12 — вклад\n"
    "/loan 120000 0 12 — кредит\n"
    "/convert 100 USD RUB — конвертация\n"
)


async def receive_text(update, context):
    words = update.message.text.split()
    action = words[0].lstrip("/").split("@")[0].lower() if words else ""
    try:
        answer = await asyncio.to_thread(make_answer, action, words[1:])
    except (ValueError, RatesError) as error:
        answer = f"Ошибка: {error}"
    await update.message.reply_text(answer)


def make_answer(action, args):
    if action in ("deposit", "loan"):
        if not args:
            return f"/{action} 10000 12 12 — сумма, годовая ставка и срок в месяцах."
        return calculation_text(action, args, "RUB")
    if action == "convert":
        return conversion_text(args)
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


def conversion_text(args):
    if not args:
        return "Пример: /convert 100 USD RUB — перевести 100 долларов в рубли."
    if len(args) not in (2, 3):
        raise ValueError("Пример конвертации: /convert 100 USD RUB")
    amount = read_decimal(args[0], "Сумма", Decimal("0.01"), 10**12)
    source = currency_code(args[1])
    target = currency_code(args[2]) if len(args) == 3 else "RUB"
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
