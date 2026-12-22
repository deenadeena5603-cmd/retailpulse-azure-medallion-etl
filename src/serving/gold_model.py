import sqlite3
from pathlib import Path
import pandas as pd

from src.storage import LakehouseStorage

VIEWS_SQL_PATH = Path(__file__).resolve().parents[2] / "sql" / "views.sql"


def build_gold_tables(storage: LakehouseStorage) -> dict[str, pd.DataFrame]:
    """Build Star Schema Gold tables from Silver Parquet datasets."""
    customers = storage.read_parquet("silver", "customers.parquet")
    products = storage.read_parquet("silver", "products.parquet")
    orders = storage.read_parquet("silver", "orders.parquet")

    dim_customer = customers[["customer_id", "name", "email", "region", "signup_date"]].copy()
    dim_product = products[["product_id", "product_name", "category", "unit_price"]].copy()

    fact_sales = orders.merge(
        dim_product[["product_id", "unit_price"]],
        on="product_id",
        how="left",
    )
    fact_sales["total_amount"] = (fact_sales["quantity"] * fact_sales["unit_price"]).round(2)
    fact_sales = fact_sales[
        ["order_id", "order_date", "customer_id", "product_id", "quantity", "unit_price", "total_amount"]
    ].copy()

    agg_daily_revenue = (
        fact_sales.groupby("order_date", as_index=False)
        .agg(order_count=("order_id", "count"), total_units=("quantity", "sum"), total_revenue=("total_amount", "sum"))
        .sort_values("order_date")
        .reset_index(drop=True)
    )

    gold_tables = {
        "dim_customer": dim_customer,
        "dim_product": dim_product,
        "fact_sales": fact_sales,
        "agg_daily_revenue": agg_daily_revenue,
    }

    for name, df in gold_tables.items():
        storage.write_parquet(df, "gold", f"{name}.parquet")

    return gold_tables


def load_gold_to_sqlite(gold_tables: dict[str, pd.DataFrame], db_path: Path) -> str:
    """Persist Gold star-schema tables and analytical views to a local SQLite database."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        for table_name, df in gold_tables.items():
            df.to_sql(table_name, conn, if_exists="replace", index=False)
        if VIEWS_SQL_PATH.exists():
            conn.executescript(VIEWS_SQL_PATH.read_text(encoding="utf-8"))
    return str(db_path)
