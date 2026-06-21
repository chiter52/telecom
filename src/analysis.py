"""Расчёт оттока по сегментам и метрики риска."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
REPORTS = ROOT / "reports"
TABLES = REPORTS / "tables"


def churn_rate_by(df: pd.DataFrame, col: str, overall: float) -> pd.DataFrame:
    table = (
        df.groupby(col, observed=True)
        .agg(
            Клиентов=("ChurnFlag", "size"),
            Ушло=("ChurnFlag", "sum"),
        )
    )
    table["Отток_%"] = (table["Ушло"] / table["Клиентов"] * 100).round(2)
    table["Lift_к_общему"] = (table["Отток_%"] / overall).round(2)
    table = table.sort_values("Отток_%", ascending=False)
    return table.reset_index()


def numeric_correlation(df: pd.DataFrame) -> pd.DataFrame:
    cols = ["tenure", "MonthlyCharges", "TotalCharges", "NumServices", "ChurnFlag"]
    corr = df[cols].corr(numeric_only=True)["ChurnFlag"].drop("ChurnFlag")
    corr.name = "Корреляция_с_оттоком"
    out = corr.to_frame().reset_index().rename(columns={"index": "Показатель"})
    out["Корреляция_с_оттоком"] = out["Корреляция_с_оттоком"].round(3)
    return out.sort_values("Корреляция_с_оттоком", key=abs, ascending=False)


def build_all_tables(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    TABLES.mkdir(parents=True, exist_ok=True)
    overall = df["ChurnFlag"].mean() * 100

    segments = {
        "Тип_договора": "Contract",
        "Срок_обслуживания": "TenureGroup",
        "Интернет": "InternetService",
        "Способ_оплаты": "PaymentMethod",
        "Пожилой_клиент": "SeniorCitizen",
        "Партнёр": "Partner",
        "Иждивенцы": "Dependents",
        "Безбумажный_биллинг": "PaperlessBilling",
        "Онлайн_безопасность": "OnlineSecurity",
        "Техподдержка": "TechSupport",
        "Пол": "gender",
    }

    tables: dict[str, pd.DataFrame] = {}
    for sheet, col in segments.items():
        tables[sheet] = churn_rate_by(df, col, overall)

    tables["Общая_статистика"] = pd.DataFrame(
        {
            "Показатель": ["Всего клиентов", "Ушедших", "Доля оттока, %"],
            "Значение": [
                len(df),
                int(df["ChurnFlag"].sum()),
                round(overall, 2),
            ],
        }
    )
    tables["Корреляции"] = numeric_correlation(df)

    contracts = pd.crosstab(
        df["Contract"], df["InternetService"], values=df["ChurnFlag"],
        aggfunc="mean",
    ) * 100
    tables["Матрица_Договор_x_Интернет"] = (
        contracts.round(1).reset_index().rename(columns={"index": "Договор"})
    )

    for name, tbl in tables.items():
        tbl.to_csv(TABLES / f"{name}.csv", index=False, encoding="utf-8-sig")

    return tables


if __name__ == "__main__":
    from src.data_preprocessing import load_raw, clean

    df = clean(load_raw())
    all_tables = build_all_tables(df)
    print(f"Общий отток: {df['ChurnFlag'].mean()*100:.2f}%")
    print("\nТоп-сегменты по оттоку:")
    for name in ["Тип_договора", "Интернет", "Способ_оплаты", "Срок_обслуживания"]:
        print(f"\n=== {name} ===")
        print(all_tables[name].to_string(index=False))
