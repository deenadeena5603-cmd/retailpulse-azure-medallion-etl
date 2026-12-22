from pathlib import Path
import sqlite3
import pandas as pd

from src.config import Settings
from src.ingestion.bronze_ingest import ingest_to_bronze
from src.quality.checks import validate_silver_tables
from src.serving.gold_model import build_gold_tables, load_gold_to_sqlite
from src.storage import LakehouseStorage
from src.transformations.silver_transform import transform_bronze_to_silver


def test_medallion_end_to_end(tmp_path: Path) -> None:
    settings = Settings(storage_backend="local", local_data_dir=tmp_path)
    storage = LakehouseStorage(settings)

    bronze_paths = ingest_to_bronze(storage)
    assert set(bronze_paths.keys()) == {"customers", "products", "orders"}

    silver_tables = transform_bronze_to_silver(storage)
    assert len(silver_tables["customers"]) == 3  # 1 duplicate + 1 null PK removed
    assert len(silver_tables["products"]) == 3   # 1 negative price removed
    assert len(silver_tables["orders"]) == 3     # duplicate, cancelled, invalid date/FK removed

    # Verify rejected rows were routed to quarantine with rejection reasons
    cust_q = pd.read_csv(tmp_path / "quarantine" / "customers_rejected.csv")
    prod_q = pd.read_csv(tmp_path / "quarantine" / "products_rejected.csv")
    ord_q = pd.read_csv(tmp_path / "quarantine" / "orders_rejected.csv")
    assert len(cust_q) == 2 and "_rejection_reason" in cust_q.columns
    assert len(prod_q) == 1 and "_rejection_reason" in prod_q.columns
    assert len(ord_q) == 3 and "_rejection_reason" in ord_q.columns

    quality_results = validate_silver_tables(silver_tables)
    assert all(r.passed for r in quality_results)

    gold_tables = build_gold_tables(storage)
    assert set(gold_tables.keys()) == {"dim_customer", "dim_product", "fact_sales", "agg_daily_revenue"}
    assert gold_tables["fact_sales"]["total_amount"].sum() == 228.0  # (2*18.5) + (1*65) + (3*42)

    db_path = load_gold_to_sqlite(gold_tables, tmp_path / "gold" / "analytics.db")
    with sqlite3.connect(db_path) as conn:
        count = conn.execute("SELECT COUNT(*) FROM fact_sales").fetchone()[0]
        assert count == 3
        ltv_rows = conn.execute("SELECT COUNT(*) FROM vw_customer_lifetime_value").fetchone()[0]
        assert ltv_rows == 3
