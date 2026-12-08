# %% Загрузка и очистка
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


folder = Path(__file__).resolve().parent if "__file__" in globals() else Path.cwd()
raw = pd.read_csv(folder / "cbr_cny_kzt_2025.csv", dtype=str)
data = raw.assign(
    date=pd.to_datetime(raw["date"], format="%d.%m.%Y", errors="coerce"),
    nominal=pd.to_numeric(raw["nominal"], errors="coerce"),
    value_rub=pd.to_numeric(raw["value_rub"].str.replace(",", ".", regex=False), errors="coerce"),
)
data = data.dropna().drop_duplicates(subset=["date", "currency"])
data = data[(data["nominal"] > 0) & (data["value_rub"] > 0)].copy()
data["rub_per_unit"] = data["value_rub"] / data["nominal"]
rates = data.pivot(index="date", columns="currency", values="rub_per_unit").sort_index().dropna()
returns = rates.pct_change().dropna() * 100
print(f"Строк в CSV: {len(raw)}. Дат с обоими курсами: {len(rates)}.")

# %% Проверка гипотезы
cny, kzt = returns["CNY"], returns["KZT"]
correlation = cny.corr(kzt, method="pearson")
shifted_correlations = [
    cny.corr(pd.Series(np.roll(kzt.to_numpy(), shift), index=kzt.index), method="pearson")
    for shift in range(len(kzt))
]
# сдвиг 0 даёт наблюдаемое совпадение дат и входит в распределение сравнения
p_value = np.mean(np.abs(shifted_correlations) >= abs(correlation) - 1e-12)
print(f"n={len(returns)}, r={correlation:.4f}, p={p_value:.4f}")
print("H0 отклоняется при α=0.05." if p_value < 0.05 else "Оснований отклонить H0 при α=0.05 нет.")

# %% Визуализация
fig, (time_plot, scatter) = plt.subplots(1, 2, figsize=(11, 4), layout="constrained")
for code, color in (("CNY", "#205f8b"), ("KZT", "#a74426")):
    time_plot.plot(returns.index, returns[code], label=code, color=color, alpha=0.82, linewidth=1)
time_plot.axhline(0, color="#888888", linewidth=0.7)
time_plot.set(title="Изменения курсов к рублю", xlabel="Дата", ylabel="Изменение, %")
time_plot.legend()
time_plot.tick_params(axis="x", labelrotation=25)
scatter.scatter(cny, kzt, color="#205f8b", alpha=0.58, s=22, edgecolors="none")
scatter.axhline(0, color="#aaaaaa", linewidth=0.7)
scatter.axvline(0, color="#aaaaaa", linewidth=0.7)
scatter.set(title=f"Парные изменения, r = {correlation:.2f}", xlabel="CNY, %", ylabel="KZT, %")
fig.savefig(folder / "fx_changes.png", dpi=180, bbox_inches="tight")
if "__file__" not in globals():
    plt.show()
