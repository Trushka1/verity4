from decimal import Decimal
from pathlib import Path
from urllib.request import urlopen
from xml.etree import ElementTree


CBR_URL = "https://www.cbr.ru/scripts/XML_daily.asp"
MIRROR_URL = "https://cbr-xml-daily.ru/daily_utf8.xml"
BACKUP_FILE = Path(__file__).with_name("rates_backup.xml")
CURRENCIES = ("RUB", "USD", "EUR", "CNY")


class RatesError(Exception):
    """ошибка загрузки или чтения курсов"""


def read_rates_xml(data):
    try:
        root = ElementTree.fromstring(data)
        date = root.attrib["Date"]
        rubles_per_unit = {"RUB": Decimal(1)}
        for item in root.findall("Valute"):
            code = item.findtext("CharCode")
            if code in CURRENCIES and code != "RUB":
                nominal = Decimal(item.findtext("Nominal", "0"))
                value = Decimal(item.findtext("Value", "").replace(",", "."))
                if not nominal.is_finite() or not value.is_finite() or nominal <= 0 or value <= 0:
                    raise ValueError("неверный курс")
                rubles_per_unit[code] = value / nominal
        if not date or any(code not in rubles_per_unit for code in CURRENCIES):
            raise ValueError("неполные данные")
        return date, rubles_per_unit
    except (ElementTree.ParseError, KeyError, ValueError, ArithmeticError) as error:
        raise RatesError("Банк России вернул некорректные данные.") from error


def get_rates():
    for url in (CBR_URL, MIRROR_URL):
        try:
            with urlopen(url, timeout=5) as response:
                data = response.read(500_001)
            if len(data) > 500_000:
                raise RatesError("Ответ API слишком большой.")
            return read_rates_xml(data)
        except (OSError, RatesError):
            continue

    try:
        date, rates = read_rates_xml(BACKUP_FILE.read_bytes())
    except (OSError, RatesError) as error:
        raise RatesError("Не удалось получить курсы. Попробуйте позже.") from error
    return f"{date} (сохранённая копия)", rates


def currency_code(text):
    code = text.upper()
    if code not in CURRENCIES:
        raise ValueError("Доступные валюты: RUB, USD, EUR, CNY.")
    return code


def convert(amount, source, target, rubles_per_unit):
    return amount * rubles_per_unit[source] / rubles_per_unit[target]
