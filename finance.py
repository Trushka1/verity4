from decimal import Decimal, InvalidOperation


def read_decimal(text, label, low, high):
    try:
        value = Decimal(text.replace(",", "."))
    except InvalidOperation:
        raise ValueError(f"{label}: введите число, например 1250,50") from None
    if not value.is_finite() or not low <= value <= high:
        raise ValueError(f"{label}: допустимо от {low} до {high}")
    # шесть знаков после точки достаточно для учебных расчётов
    rounded = value.quantize(Decimal("0.000001"))
    if rounded != value:
        raise ValueError(f"{label}: используйте не более шести знаков после запятой")
    return rounded


def read_calculation(args, example):
    if len(args) != 3:
        raise ValueError(f"Нужны сумма, годовая ставка и срок в месяцах. Пример: {example}")
    amount = read_decimal(args[0], "Сумма", Decimal("0.01"), 10**12)
    rate = read_decimal(args[1], "Ставка", 0, 100)
    try:
        months = int(args[2])
    except ValueError:
        raise ValueError("Срок: введите целое число месяцев") from None
    if not 1 <= months <= 600:
        raise ValueError("Срок: введите целое число месяцев от 1 до 600")
    return amount, rate, months


def deposit(amount, yearly_percent, months):
    """вклад с ежемесячной капитализацией"""
    monthly_rate = yearly_percent / Decimal(1200)
    total = amount * (1 + monthly_rate) ** months
    return total, total - amount


def loan(amount, yearly_percent, months):
    """кредит с одинаковыми ежемесячными платежами"""
    monthly_rate = yearly_percent / Decimal(1200)
    if monthly_rate == 0:
        payment = amount / months
        return payment, amount, Decimal(0)
    payment = amount * monthly_rate / (1 - (1 + monthly_rate) ** (-months))
    total = payment * months
    return payment, total, total - amount


def money(amount):
    return f"{amount:,.2f}".replace(",", " ").replace(".", ",")
