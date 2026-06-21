"""Визуализация оттока по сегментам."""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

ROOT = Path(__file__).resolve().parent.parent
FIG = ROOT / "reports" / "figures"

PALETTE = {"Нет": "#2ecc71", "Да": "#e74c3c"}
ACCENT = "#e74c3c"
NEUTRAL = "#3498db"
BG = "#f8f9fa"


def _setup_style() -> None:
    sns.set_theme(style="whitegrid", context="talk")
    plt.rcParams.update({
        "figure.facecolor": "white",
        "axes.facecolor": BG,
        "axes.edgecolor": "#cccccc",
        "font.family": "DejaVu Sans",
        "axes.titleweight": "bold",
        "axes.titlepad": 16,
    })


def _save(fig, name: str) -> None:
    FIG.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(FIG / f"{name}.png", dpi=130, bbox_inches="tight")
    plt.close(fig)


def _annotate_bars(ax, fmt: str = "{:.1f}%") -> None:
    for p in ax.patches:
        h = p.get_height()
        if pd.isna(h):
            continue
        ax.annotate(
            fmt.format(h),
            (p.get_x() + p.get_width() / 2, h),
            ha="center", va="bottom", fontsize=12, fontweight="bold",
            xytext=(0, 4), textcoords="offset points",
        )


def plot_churn_balance(df: pd.DataFrame) -> None:
    _setup_style()
    counts = df["Churn"].map({"Yes": "Да", "No": "Нет"}).value_counts()
    fig, ax = plt.subplots(figsize=(7, 7))
    colors = [PALETTE[k] for k in counts.index]
    wedges, _, autotexts = ax.pie(
        counts.values, labels=counts.index, colors=colors,
        autopct="%1.1f%%", startangle=90, pctdistance=0.78,
        wedgeprops=dict(width=0.42, edgecolor="white", linewidth=2),
        textprops=dict(fontsize=15, fontweight="bold"),
    )
    for t in autotexts:
        t.set_color("white")
        t.set_fontsize(14)
    ax.set_title("Общий баланс: кто остался, а кто ушёл")
    _save(fig, "01_churn_balance")


def plot_segment(df: pd.DataFrame, col: str, title: str, fname: str,
                 order=None, horizontal: bool = False) -> None:
    _setup_style()
    rate = df.groupby(col, observed=True)["ChurnFlag"].mean() * 100
    rate = rate.reindex(order) if order else rate.sort_values(ascending=False)

    fig, ax = plt.subplots(figsize=(11, 6))
    overall = df["ChurnFlag"].mean() * 100
    ax.axhline(overall, ls="--", color="#7f8c8d", lw=1.5,
               label=f"Средний отток: {overall:.1f}%")

    if horizontal:
        bars = ax.barh(rate.index.astype(str), rate.values, color=NEUTRAL)
        ax.set_xlabel("Доля оттока, %")
        ax.bar_label(bars, fmt="%.1f%%", padding=3, fontweight="bold")
    else:
        ax.bar(rate.index.astype(str), rate.values, color=NEUTRAL)
        ax.set_ylabel("Доля оттока, %")
        _annotate_bars(ax)
        ax.tick_params(axis="x", rotation=20)

    ax.set_ylim(0, max(rate.max() * 1.2, overall * 1.4))
    ax.legend(loc="upper right")
    ax.set_title(title)
    _save(fig, fname)


def plot_charges(df: pd.DataFrame) -> None:
    _setup_style()
    fig, axes = plt.subplots(1, 2, figsize=(15, 6))
    churn_label = df["Churn"].map({"Yes": "Ушедшие", "No": "Оставшиеся"})

    sns.kdeplot(data=df.assign(churn=churn_label), x="MonthlyCharges",
                hue="churn", fill=True, common_norm=False, alpha=0.5,
                palette={"Ушедшие": ACCENT, "Оставшиеся": "#2ecc71"}, ax=axes[0])
    axes[0].set_title("Ежемесячный платёж")
    axes[0].set_xlabel("MonthlyCharges, $")

    sns.boxplot(data=df.assign(churn=churn_label), x="churn", y="tenure",
                hue="churn", legend=False,
                palette={"Ушедшие": ACCENT, "Оставшиеся": "#2ecc71"}, ax=axes[1])
    axes[1].set_title("Срок обслуживания (tenure)")
    axes[1].set_xlabel("")
    axes[1].set_ylabel("месяцев")
    _save(fig, "03_charges_and_tenure")


def plot_correlation_heatmap(df: pd.DataFrame) -> None:
    _setup_style()
    cols = ["tenure", "MonthlyCharges", "TotalCharges", "NumServices", "ChurnFlag"]
    corr = df[cols].corr()
    fig, ax = plt.subplots(figsize=(9, 7.5))
    sns.heatmap(
        corr, annot=True, fmt=".2f", cmap="RdBu_r", center=0, vmin=-1, vmax=1,
        square=True, linewidths=0.5, cbar_kws={"shrink": 0.8},
        xticklabels=["Срок", "Мес.платёж", "Всего", "Услуг", "Отток"],
        yticklabels=["Срок", "Мес.платёж", "Всего", "Услуг", "Отток"], ax=ax,
    )
    ax.set_title("Корреляция числовых признаков с оттоком")
    _save(fig, "04_correlation")


def plot_dashboard(df: pd.DataFrame) -> None:
    _setup_style()
    overall = df["ChurnFlag"].mean() * 100
    layout = [
        ("Contract", "Тип договора"),
        ("InternetService", "Интернет"),
        ("PaymentMethod", "Способ оплаты"),
        ("TenureGroup", "Срок обслуживания"),
        ("TechSupport", "Техподдержка"),
        ("OnlineSecurity", "Онлайн-безопасность"),
    ]
    fig, axes = plt.subplots(2, 3, figsize=(20, 11))
    for ax, (col, title) in zip(axes.flat, layout):
        rate = df.groupby(col, observed=True)["ChurnFlag"].mean() * 100
        rate = rate.sort_values(ascending=False)
        ax.bar(range(len(rate)), rate.values, color=NEUTRAL,
               edgecolor="white")
        ax.axhline(overall, ls="--", color="#7f8c8d", lw=1.2)
        ax.set_xticks(range(len(rate)))
        ax.set_xticklabels([str(x) for x in rate.index], rotation=25, ha="right",
                           fontsize=10)
        ax.set_title(title, fontsize=14)
        ax.set_ylim(0, max(rate.max() * 1.25, 10))
        ax.set_ylabel("%")
        for i, v in enumerate(rate.values):
            ax.text(i, v + 1, f"{v:.0f}%", ha="center", fontweight="bold", fontsize=11)
    fig.suptitle(f"Отток по ключевым сегментам (общий уровень: {overall:.1f}%)",
                 fontsize=18, fontweight="bold")
    _save(fig, "05_dashboard")


def build_all_figures(df: pd.DataFrame) -> list[str]:
    _setup_style()
    plot_churn_balance(df)
    plot_segment(
        df, "Contract", "Отток по типу договора", "02a_by_contract",
        order=["Month-to-month", "One year", "Two year"],
    )
    plot_segment(
        df, "TenureGroup", "Отток по сроку обслуживания", "02b_by_tenure",
        order=["0–12 мес", "13–24 мес", "25–36 мес", "37–48 мес", "49–60 мес", "60+ мес"],
    )
    plot_segment(df, "InternetService", "Отток по типу интернета", "02c_by_internet")
    plot_segment(
        df, "PaymentMethod", "Отток по способу оплаты", "02d_by_payment",
        horizontal=True,
    )
    plot_charges(df)
    plot_correlation_heatmap(df)
    plot_dashboard(df)

    figures = sorted(p.name for p in FIG.glob("*.png"))
    return figures
