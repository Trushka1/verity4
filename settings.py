import json
from pathlib import Path

from rates import currency_code


SETTINGS_FILE = Path(__file__).with_name("settings.json")


def load_settings(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except (UnicodeError, json.JSONDecodeError):
        raise ValueError("Файл настроек повреждён.") from None
    if not isinstance(data, dict):
        raise ValueError("Файл настроек должен содержать словарь.")
    return data


def get_currency(user_id, path=SETTINGS_FILE):
    code = load_settings(path).get(str(user_id), "RUB")
    if not isinstance(code, str):
        raise ValueError("В файле настроек указан неверный код валюты.")
    return currency_code(code)


def save_currency(user_id, currency, path=SETTINGS_FILE):
    data = load_settings(path)
    data[str(user_id)] = currency_code(currency)
    # сначала записываем целый новый файл, затем заменяем старый
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(data, indent=2), encoding="utf-8")
    temporary.replace(path)
