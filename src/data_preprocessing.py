"""Загрузка и очистка данных телеком-оператора."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "WA_Fn_UseC_Telco_Customer_Churn.csv"

TENURE_BINS = [-1, 12, 24, 36, 48, 60, 200]
TENURE_LABELS = ["0–12 мес", "13–24 мес", "25–36 мес", "37–48 мес", "49–60 мес", "60+ мес"]


def load_raw() -> pd.DataFrame:
    return pd.read_csv(DATA_PATH)


def clean(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    # TotalCharges: пустые строки -> NaN, приводим к числу
    df["TotalCharges"] = pd.to_numeric(df["TotalCharges"], errors="coerce")

    # Удаляем строки без TotalCharges (новые клиенты, tenure = 0)
    before = len(df)
    df = df.dropna(subset=["TotalCharges"]).reset_index(drop=True)
    dropped = before - len(df)

    # SeniorCitizen: 0/1 -> человекочитаемые значения
    df["SeniorCitizen"] = df["SeniorCitizen"].map({0: "Нет", 1: "Да"})

    # Целевая переменная в виде флага
    df["ChurnFlag"] = (df["Churn"] == "Yes").astype(int)

    # Группировка по сроку обслуживания
    df["TenureGroup"] = pd.cut(
        df["tenure"], bins=TENURE_BINS, labels=TENURE_LABELS
    )

    # Счётчик подключённых платных услуг (оценка «глубины» тарифа)
    services = [
        "PhoneService", "OnlineSecurity", "OnlineBackup", "DeviceProtection",
        "TechSupport", "StreamingTV", "StreamingMovies",
    ]
    df["NumServices"] = df[services].apply(
        lambda col: (col == "Yes").astype(int)
    ).sum(axis=1)

    return df


def summary(cleaned: pd.DataFrame) -> dict:
    return {
        "rows": len(cleaned),
        "columns": cleaned.shape[1],
        "missing_total": int(cleaned.isna().sum().sum()),
        "churn_rate": round(cleaned["ChurnFlag"].mean() * 100, 2),
        "dtypes": cleaned.dtypes.astype(str).to_dict(),
    }


if __name__ == "__main__":
    raw = load_raw()
    df = clean(raw)
    info = summary(df)
    print(f"Сырых строк: {len(raw)} -> после очистки: {info['rows']}")
    print(f"Пропуски: {info['missing_total']}")
    print(f"Общий отток: {info['churn_rate']}%")
    print(df.head())
