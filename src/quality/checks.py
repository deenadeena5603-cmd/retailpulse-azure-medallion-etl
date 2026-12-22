from dataclasses import dataclass
import pandas as pd


@dataclass
class QualityCheckResult:
    table: str
    passed: bool
    row_count: int
    errors: list[str]


def validate_silver_tables(tables: dict[str, pd.DataFrame]) -> list[QualityCheckResult]:
    """Run automated data quality assertions on Silver tables."""
    results: list[QualityCheckResult] = []

    customers = tables["customers"]
    c_errors: list[str] = []
    if customers.empty:
        c_errors.append("customers table is empty")
    if customers["customer_id"].isna().any() or not customers["customer_id"].is_unique:
        c_errors.append("customer_id must be non-null and unique")
    results.append(QualityCheckResult("customers", not c_errors, len(customers), c_errors))

    products = tables["products"]
    p_errors: list[str] = []
    if products.empty:
        p_errors.append("products table is empty")
    if products["product_id"].isna().any() or not products["product_id"].is_unique:
        p_errors.append("product_id must be non-null and unique")
    if (products["unit_price"] <= 0).any():
        p_errors.append("unit_price must be positive")
    results.append(QualityCheckResult("products", not p_errors, len(products), p_errors))

    orders = tables["orders"]
    o_errors: list[str] = []
    if orders.empty:
        o_errors.append("orders table is empty")
    if orders["order_id"].isna().any() or not orders["order_id"].is_unique:
        o_errors.append("order_id must be non-null and unique")
    if (orders["quantity"] <= 0).any():
        o_errors.append("quantity must be positive")
    if not orders["customer_id"].isin(customers["customer_id"]).all():
        o_errors.append("orphan customer_id found in orders")
    if not orders["product_id"].isin(products["product_id"]).all():
        o_errors.append("orphan product_id found in orders")
    results.append(QualityCheckResult("orders", not o_errors, len(orders), o_errors))

    return results
