"""Выгрузка сводных таблиц в Excel с оформлением."""
from __future__ import annotations

from pathlib import Path

import pandas as pd
from openpyxl.chart import BarChart, Reference
from openpyxl.formatting.rule import ColorScaleRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "reports" / "telecom_churn_report.xlsx"

HEADER_FILL = PatternFill("solid", fgColor="2C3E50")
HEADER_FONT = Font(bold=True, color="FFFFFF", size=11)
TITLE_FONT = Font(bold=True, size=14, color="2C3E50")
CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)
LEFT = Alignment(horizontal="left", vertical="center")
CHURN_SCALE = ColorScaleRule(
    start_type="num", start_value=0, start_color="2ECC71",
    mid_type="num", mid_value=30, mid_color="F1C40F",
    end_type="num", end_value=70, end_color="E74C3C",
)


def _autosize(ws) -> None:
    for col in ws.columns:
        letter = get_column_letter(col[0].column)
        length = max(
            (len(str(c.value)) for c in col if c.value is not None),
            default=10,
        )
        ws.column_dimensions[letter].width = min(max(length + 2, 10), 42)


def _style_header(ws, n_cols: int) -> None:
    for c in range(1, n_cols + 1):
        cell = ws.cell(row=1, column=c)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = CENTER
    ws.freeze_panes = "A2"
    ws.row_dimensions[1].height = 26


def _add_bar_chart(ws, labels_col: int, values_col: int,
                   title: str, start_row: int) -> None:
    chart = BarChart()
    chart.type = "bar"
    chart.title = title
    chart.y_axis.title = "Доля оттока, %"
    chart.x_axis.title = ""
    chart.height = 10
    chart.width = 18
    data = Reference(ws, min_col=values_col, min_row=1,
                     max_row=ws.max_row, max_col=values_col)
    cats = Reference(ws, min_col=labels_col, min_row=2, max_row=ws.max_row)
    chart.add_data(data, titles_from_data=True)
    chart.set_categories(cats)
    chart.legend = None
    ws.add_chart(chart, f"{get_column_letter(ws.max_column + 2)}{start_row}")


def write_workbook(df: pd.DataFrame, tables: dict[str, pd.DataFrame]) -> Path:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    overall = df["ChurnFlag"].mean() * 100

    with pd.ExcelWriter(OUT, engine="openpyxl") as writer:
        cover = pd.DataFrame(
            {
                "Показатель": [
                    "Источник", "Всего клиентов", "Ушедших клиентов",
                    "Общая доля оттока", "Период (срок), мес", "Число сегментов",
                ],
                "Значение": [
                    "IBM Telco Customer Churn", len(df), int(df["ChurnFlag"].sum()),
                    f"{overall:.2f}%", f"{df['tenure'].min()}–{df['tenure'].max()}",
                    len(tables) - 1,
                ],
            }
        )
        cover.to_excel(writer, sheet_name="Сводка", index=False)

        for sheet, table in tables.items():
            table.to_excel(writer, sheet_name=sheet[:31], index=False)

        wb = writer.book
        ws = wb["Сводка"]
        ws["A1"].font = TITLE_FONT
        _style_header(ws, 2)
        _autosize(ws)

        for sheet, table in tables.items():
            ws = wb[sheet[:31]]
            n_cols = table.shape[1]
            _style_header(ws, n_cols)
            _autosize(ws)
            for c in range(1, n_cols + 1):
                for r in range(2, ws.max_row + 1):
                    ws.cell(row=r, column=c).alignment = LEFT

            churn_col = None
            for i, name in enumerate(table.columns, start=1):
                if name == "Отток_%":
                    churn_col = i

            if churn_col and ws.max_row > 2:
                letter = get_column_letter(churn_col)
                ws.conditional_formatting.add(
                    f"{letter}2:{letter}{ws.max_row}", CHURN_SCALE,
                )
                label_col = table.columns[0]
                _add_bar_chart(
                    ws, list(table.columns).index(label_col) + 1,
                    churn_col, f"Отток: {sheet}", 2,
                )

            if "Матрица" in sheet:
                last = get_column_letter(n_cols)
                ws.conditional_formatting.add(
                    f"B2:{last}{ws.max_row}", CHURN_SCALE,
                )

    return OUT


if __name__ == "__main__":
    from src.analysis import build_all_tables
    from src.data_preprocessing import clean, load_raw

    df = clean(load_raw())
    path = write_workbook(df, build_all_tables(df))
    print(f"Saved: {path}")
