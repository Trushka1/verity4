import csv
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen
from xml.etree import ElementTree


URL = "https://www.cbr.ru/scripts/XML_dynamic.asp"
DATA = Path(__file__).with_name("cbr_cny_kzt_2025.csv")


def main():
    rows = []
    for code, identifier in (("CNY", "R01375"), ("KZT", "R01335")):
        params = urlencode({
            "date_req1": "01/01/2025", "date_req2": "31/12/2025",
            "VAL_NM_RQ": identifier,
        })
        with urlopen(f"{URL}?{params}", timeout=15) as response:
            root = ElementTree.fromstring(response.read())
        records = root.findall("Record")
        if not records:
            raise RuntimeError(f"Нет записей для {code}")
        for item in records:
            rows.append((item.attrib["Date"], code, item.findtext("Nominal"), item.findtext("Value")))
    with DATA.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["date", "currency", "nominal", "value_rub"])
        writer.writerows(rows)
    print(f"Записано строк: {len(rows)}")


if __name__ == "__main__":
    main()
