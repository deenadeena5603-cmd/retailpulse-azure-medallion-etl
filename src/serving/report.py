import sqlite3
from pathlib import Path

from src.config import get_settings


def print_gold_report(db_path: Path) -> None:
    """Print KPI summaries from the Gold SQLite views."""
    if not db_path.exists():
        raise FileNotFoundError(f"Gold database not found at {db_path}. Run `python -m src.run_pipeline` first.")

    with sqlite3.connect(db_path) as conn:
        print("\n=== Customer Lifetime Value ===")
        for row in conn.execute("SELECT customer_id, name, region, total_orders, lifetime_value FROM vw_customer_lifetime_value"):
            print(f"  {row[0]} | {row[1]} ({row[2]}) -> orders={row[3]}, LTV=${row[4]:.2f}")

        print("\n=== Product Performance ===")
        for row in conn.execute("SELECT product_id, product_name, units_sold, total_revenue FROM vw_product_performance"):
            print(f"  {row[0]} | {row[1]} -> units={row[2]}, revenue=${row[3]:.2f}")

        print("\n=== Regional Sales ===")
        for row in conn.execute("SELECT region, order_count, total_revenue FROM vw_regional_sales"):
            print(f"  {row[0]} -> orders={row[1]}, revenue=${row[2]:.2f}")


if __name__ == "__main__":
    settings = get_settings()
    print_gold_report(settings.local_data_dir / "gold" / "analytics.db")
