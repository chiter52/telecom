"""Запуск полного цикла анализа оттока клиентов телеком-оператора.

Этапы:
  1. Загрузка и очистка данных (pandas)
  2. Расчёт оттока по сегментам + сохранение сводных таблиц
  3. Построение визуализаций
  4. Выгрузка сводных таблиц в Excel с оформлением
"""
from __future__ import annotations

import time

from src.analysis import build_all_tables
from src.data_preprocessing import clean, load_raw, summary
from src.excel_report import write_workbook
from src.visualizations import build_all_figures


def main() -> None:
    t0 = time.perf_counter()
    print("=" * 60)
    print("Анализ оттока клиентов телеком-оператора")
    print("=" * 60)

    print("\n[1/4] Загрузка и очистка данных ...")
    df = clean(load_raw())
    info = summary(df)
    print(f"      Клиентов после очистки: {info['rows']:,}")
    print(f"      Удалено дубликатов TotalCharges: "
          f"{7043 - info['rows']}")
    print(f"      Пропусков: {info['missing_total']}")
    print(f"      Общая доля оттока: {info['churn_rate']}%")

    print("\n[2/4] Расчёт оттока по сегментам ...")
    tables = build_all_tables(df)
    print(f"      Сформировано таблиц: {len(tables)}")
    for name in ["Тип_договора", "Интернет", "Способ_оплаты"]:
        t = tables[name]
        top = t.iloc[0]
        print(f"      • {name}: максимум оттока у «{top.iloc[0]}» — {top['Отток_%']}%")

    print("\n[3/4] Визуализации ...")
    figures = build_all_figures(df)
    print(f"      Сохранено графиков: {len(figures)}")

    print("\n[4/4] Excel-отчёт ...")
    path = write_workbook(df, tables)
    print(f"      Отчёт: {path}")

    print(f"\nГотово за {time.perf_counter() - t0:.1f} с.")


if __name__ == "__main__":
    main()
