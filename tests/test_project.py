import tempfile
import unittest
from decimal import Decimal
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import bot
from finance import deposit, loan, money, read_calculation
from rates import CBR_URL, MIRROR_URL, RatesError, convert, get_rates, read_rates_xml
from settings import get_currency, save_currency


class FinanceTests(unittest.TestCase):
    def test_deposit(self):
        total, interest = deposit(Decimal(10000), Decimal(12), 12)
        self.assertEqual(money(total), "11 268,25")
        self.assertEqual(money(interest), "1 268,25")

    def test_zero_rate_loan(self):
        self.assertEqual(loan(Decimal(120000), Decimal(0), 12), (10000, 120000, 0))

    def test_positive_rate_loan(self):
        payment, total, extra = loan(Decimal(100000), Decimal(12), 12)
        self.assertEqual(money(payment), "8 884,88")
        self.assertEqual(money(total), "106 618,55")
        self.assertEqual(total - extra, 100000)

    def test_input_with_comma(self):
        self.assertEqual(read_calculation(["1000,50", "12,5", "6"], "/loan"),
                         (Decimal("1000.50"), Decimal("12.5"), 6))

    def test_invalid_input(self):
        for args in (["nan", "12", "6"], ["100", "-1", "6"], ["100", "12", "0"], []):
            with self.subTest(args=args), self.assertRaises(ValueError):
                read_calculation(args, "/loan")


class RateTests(unittest.TestCase):
    def test_nominal_and_conversion(self):
        data = b"""<ValCurs Date="01.01.2025">
        <Valute><CharCode>USD</CharCode><Nominal>1</Nominal><Value>90,00</Value></Valute>
        <Valute><CharCode>EUR</CharCode><Nominal>1</Nominal><Value>100,00</Value></Valute>
        <Valute><CharCode>CNY</CharCode><Nominal>10</Nominal><Value>120,00</Value></Valute>
        </ValCurs>"""
        date, rates = read_rates_xml(data)
        self.assertEqual(date, "01.01.2025")
        self.assertEqual(rates["CNY"], 12)
        self.assertEqual(convert(Decimal(10), "USD", "EUR", rates), 9)

    def test_broken_reply(self):
        with self.assertRaises(RatesError):
            read_rates_xml(b"<not-xml")

    def test_mirror_when_primary_is_unavailable(self):
        data = Path(__file__).resolve().parents[1].joinpath("rates_backup.xml").read_bytes()
        with patch("rates.urlopen", side_effect=[TimeoutError(), BytesIO(data)]) as open_url:
            date, prices = get_rates()
        self.assertEqual([call.args[0] for call in open_url.call_args_list], [CBR_URL, MIRROR_URL])
        self.assertEqual(date, "08.12.2026")
        self.assertEqual(prices["USD"], Decimal("83.2502"))

    def test_backup_when_both_sources_are_unavailable(self):
        with patch("rates.urlopen", side_effect=TimeoutError()):
            date, prices = get_rates()
        self.assertEqual(date, "08.12.2026 (сохранённая копия)")
        self.assertEqual(prices["EUR"], Decimal("89.9185"))


class SettingsTests(unittest.TestCase):
    def test_settings_are_saved_separately(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "settings.json"
            self.assertEqual(get_currency(1, path), "RUB")
            save_currency(1, "USD", path)
            save_currency(2, "CNY", path)
            save_currency(1, "EUR", path)
            self.assertEqual(get_currency(1, path), "EUR")
            self.assertEqual(get_currency(2, path), "CNY")

    def test_corrupt_settings(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "settings.json"
            path.write_text("{", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "повреждён"):
                get_currency(1, path)


class BotTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.reply = AsyncMock()
        self.update = SimpleNamespace(
            message=SimpleNamespace(text="", reply_text=self.reply),
            effective_user=SimpleNamespace(id=1),
        )
        self.context = None

    async def test_button_and_text(self):
        with patch("bot.get_currency", return_value="USD"):
            for value in ("Вклад", "вклад неверно", "вклад 10000 12 12"):
                self.update.message.text = value
                await bot.receive_text(self.update, self.context)
        self.assertIn("/deposit 10000 12 12", self.reply.await_args_list[0].args[0])
        self.assertIn("Ошибка", self.reply.await_args_list[1].args[0])
        self.assertIn("11 268,25 USD", self.reply.await_args.args[0])

    async def test_api_unavailable(self):
        self.update.message.text = "/convert 100 USD RUB"
        with patch("bot.get_rates", side_effect=RatesError("Нет связи")):
            await bot.receive_text(self.update, self.context)
        self.assertIn("Нет связи", self.reply.await_args.args[0])

    async def test_conversion_uses_saved_currency(self):
        table = {"USD": Decimal(90), "EUR": Decimal(100)}
        with patch("bot.get_currency", return_value="EUR"), patch("bot.get_rates", return_value=("01.01.2025", table)):
            result = bot.make_answer("convert", ["100", "USD"], 1)
        self.assertIn("90,00 EUR", result)


if __name__ == "__main__":
    unittest.main()
