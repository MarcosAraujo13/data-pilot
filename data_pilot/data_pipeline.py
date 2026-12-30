"""Limpeza e padronização do CSV de vendas."""

from __future__ import annotations

import unicodedata
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_PATH = ROOT / "data" / "raw" / "sales.csv"
CLEAN_PATH = ROOT / "data" / "processed" / "sales_clean.csv"

REQUIRED_COLUMNS = {
    "order_id",
    "order_date",
    "customer_id",
    "category",
    "quantity",
    "unit_price",
    "status",
}

STATUS_MAP = {
    "completed": "concluido",
    "complete": "concluido",
    "concluido": "concluido",
    "concluida": "concluido",
    "finalizado": "concluido",
    "finalizada": "concluido",
    "canceled": "cancelado",
    "cancelled": "cancelado",
    "cancelado": "cancelado",
    "cancelada": "cancelado",
    "pending": "pendente",
    "pendente": "pendente",
}


def normalize_text(value: object) -> str:
    """Remove acentos e padroniza espaços e caixa para comparar textos."""
    if pd.isna(value):
        return ""
    text = str(value).strip().lower()
    return "".join(
        char
        for char in unicodedata.normalize("NFKD", text)
        if not unicodedata.combining(char)
    )


def parse_number(values: pd.Series) -> pd.Series:
    """Aceita números com ponto decimal ou no formato brasileiro (1.234,56)."""
    if pd.api.types.is_numeric_dtype(values):
        return pd.to_numeric(values, errors="coerce")

    text = values.astype("string").str.strip()
    has_comma_decimal = text.str.contains(",", regex=False, na=False)
    text = text.where(~has_comma_decimal, text.str.replace(".", "", regex=False))
    text = text.str.replace(",", ".", regex=False)
    return pd.to_numeric(text, errors="coerce")


def clean_sales_data(
    input_path: Path = RAW_PATH,
    output_path: Path = CLEAN_PATH,
) -> pd.DataFrame:
    """Lê, valida, deduplica e grava as vendas em CSV no formato brasileiro."""
    raw = pd.read_csv(input_path, encoding="utf-8-sig")
    raw.columns = [str(column).strip().lower() for column in raw.columns]

    missing = sorted(REQUIRED_COLUMNS - set(raw.columns))
    if missing:
        raise ValueError(f"Colunas obrigatórias ausentes em {input_path}: {', '.join(missing)}")

    cleaned = raw.drop_duplicates().copy()
    cleaned["order_id"] = cleaned["order_id"].astype("string").str.strip()
    cleaned["customer_id"] = cleaned["customer_id"].astype("string").str.strip()
    cleaned["category"] = cleaned["category"].astype("string").str.strip()
    if "city" in cleaned.columns:
        cleaned["city"] = cleaned["city"].astype("string").str.strip()

    cleaned["order_date"] = pd.to_datetime(cleaned["order_date"], errors="coerce")
    cleaned["quantity"] = parse_number(cleaned["quantity"])
    cleaned["unit_price"] = parse_number(cleaned["unit_price"])

    normalized_status = cleaned["status"].map(normalize_text)
    cleaned["status"] = normalized_status.map(STATUS_MAP).fillna(normalized_status)

    valid_rows = (
        cleaned["order_id"].notna()
        & cleaned["order_id"].ne("")
        & cleaned["customer_id"].notna()
        & cleaned["customer_id"].ne("")
        & cleaned["category"].notna()
        & cleaned["category"].ne("")
        & cleaned["order_date"].notna()
        & cleaned["quantity"].notna()
        & cleaned["unit_price"].notna()
        & cleaned["status"].notna()
        & cleaned["quantity"].gt(0)
        & cleaned["unit_price"].ge(0)
    )
    cleaned = cleaned.loc[valid_rows].copy()
    cleaned["revenue"] = (cleaned["quantity"] * cleaned["unit_price"]).round(2)
    cleaned = cleaned.sort_values(["order_date", "order_id"]).reset_index(drop=True)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    cleaned.to_csv(
        output_path,
        sep=";",
        decimal=",",
        index=False,
        encoding="utf-8-sig",
        date_format="%Y-%m-%d",
    )
    return cleaned


def load_clean_sales() -> pd.DataFrame:
    """Carrega o arquivo limpo, gerando-o quando necessário ou desatualizado."""
    if not CLEAN_PATH.exists() or CLEAN_PATH.stat().st_mtime < RAW_PATH.stat().st_mtime:
        clean_sales_data()
    return pd.read_csv(
        CLEAN_PATH,
        sep=";",
        decimal=",",
        parse_dates=["order_date"],
        encoding="utf-8-sig",
    )


if __name__ == "__main__":
    data = clean_sales_data()
    print(f"Arquivo limpo salvo em: {CLEAN_PATH}")
    print(f"Linhas válidas: {len(data)}")
