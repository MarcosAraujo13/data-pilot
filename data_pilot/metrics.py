"""Métricas de vendas. Receita e pedidos consideram apenas status concluído."""

from __future__ import annotations

import pandas as pd


def filter_category(data: pd.DataFrame, category: str | None = None) -> pd.DataFrame:
    if category is None or not str(category).strip():
        return data.copy()
    return data.loc[data["category"].astype(str).str.casefold() == str(category).casefold()].copy()


def completed_sales(data: pd.DataFrame, category: str | None = None) -> pd.DataFrame:
    selected = filter_category(data, category)
    return selected.loc[selected["status"].eq("concluido")].copy()


def total_revenue(data: pd.DataFrame, category: str | None = None) -> float:
    return round(float(completed_sales(data, category)["revenue"].sum()), 2)


def completed_order_count(data: pd.DataFrame, category: str | None = None) -> int:
    return int(completed_sales(data, category)["order_id"].nunique())


def average_order_value(data: pd.DataFrame, category: str | None = None) -> float:
    orders = completed_order_count(data, category)
    return round(total_revenue(data, category) / orders, 2) if orders else 0.0


def unique_customer_count(data: pd.DataFrame, category: str | None = None) -> int:
    return int(completed_sales(data, category)["customer_id"].nunique())


def cancellation_rate(data: pd.DataFrame, category: str | None = None) -> float:
    selected = filter_category(data, category)
    order_status = selected[["order_id", "status"]].drop_duplicates("order_id")
    total_orders = order_status["order_id"].nunique()
    if not total_orders:
        return 0.0
    canceled_orders = order_status.loc[order_status["status"].eq("cancelado"), "order_id"].nunique()
    return round(100.0 * canceled_orders / total_orders, 2)


def revenue_per_customer(data: pd.DataFrame, category: str | None = None) -> float:
    customers = unique_customer_count(data, category)
    return round(total_revenue(data, category) / customers, 2) if customers else 0.0


def monthly_revenue(data: pd.DataFrame, category: str | None = None) -> list[dict[str, object]]:
    sales = completed_sales(data, category)
    if sales.empty:
        return []
    monthly = (
        sales.assign(month=sales["order_date"].dt.to_period("M").astype(str))
        .groupby("month", as_index=False)["revenue"]
        .sum()
        .sort_values("month")
    )
    return [
        {"month": row.month, "revenue": round(float(row.revenue), 2)}
        for row in monthly.itertuples(index=False)
    ]
