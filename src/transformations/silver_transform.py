import pandas as pd

from src.storage import LakehouseStorage


def _tag_rejected(df: pd.DataFrame, reason: str) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=list(df.columns) + ["_rejection_reason"])
    out = df.copy()
    out["_rejection_reason"] = reason
    return out


def clean_customers(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    rejected_parts: list[pd.DataFrame] = []

    null_pk = df[df["customer_id"].isna()]
    if not null_pk.empty:
        rejected_parts.append(_tag_rejected(null_pk, "null_customer_id"))

    non_null = df.dropna(subset=["customer_id"]).copy()
    dupes = non_null[non_null.duplicated(subset=["customer_id"], keep="first")]
    if not dupes.empty:
        rejected_parts.append(_tag_rejected(dupes, "duplicate_customer_id"))

    cleaned = non_null.drop_duplicates(subset=["customer_id"], keep="first").copy()
    cleaned["customer_id"] = cleaned["customer_id"].astype(str).str.strip()
    cleaned["name"] = cleaned["name"].fillna("Unknown").astype(str).str.strip()
    cleaned["email"] = cleaned["email"].fillna("").astype(str).str.strip().str.lower()
    cleaned["region"] = cleaned["region"].fillna("Unknown").astype(str).str.strip()
    cleaned["signup_date"] = pd.to_datetime(cleaned["signup_date"], errors="coerce").dt.strftime("%Y-%m-%d")

    bad_dates = cleaned[cleaned["signup_date"].isna()]
    if not bad_dates.empty:
        rejected_parts.append(_tag_rejected(bad_dates, "invalid_signup_date"))

    cleaned = cleaned.dropna(subset=["signup_date"]).reset_index(drop=True)
    quarantine = pd.concat(rejected_parts, ignore_index=True) if rejected_parts else pd.DataFrame()
    return cleaned, quarantine


def clean_products(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    rejected_parts: list[pd.DataFrame] = []

    null_pk = df[df["product_id"].isna()]
    if not null_pk.empty:
        rejected_parts.append(_tag_rejected(null_pk, "null_product_id"))

    deduped = df.dropna(subset=["product_id"]).drop_duplicates(subset=["product_id"]).copy()
    deduped["unit_price"] = pd.to_numeric(deduped["unit_price"], errors="coerce")

    bad_price = deduped[deduped["unit_price"].isna() | (deduped["unit_price"] <= 0)]
    if not bad_price.empty:
        rejected_parts.append(_tag_rejected(bad_price, "invalid_or_non_positive_unit_price"))

    cleaned = deduped[deduped["unit_price"] > 0].copy()
    cleaned["product_id"] = cleaned["product_id"].astype(str).str.strip()
    cleaned["product_name"] = cleaned["product_name"].astype(str).str.strip()
    cleaned["category"] = cleaned["category"].fillna("General").astype(str).str.strip()
    cleaned = cleaned.reset_index(drop=True)

    quarantine = pd.concat(rejected_parts, ignore_index=True) if rejected_parts else pd.DataFrame()
    return cleaned, quarantine


def clean_orders(
    df: pd.DataFrame,
    valid_customer_ids: set[str],
    valid_product_ids: set[str],
) -> tuple[pd.DataFrame, pd.DataFrame]:
    rejected_parts: list[pd.DataFrame] = []

    null_keys = df[df["order_id"].isna() | df["customer_id"].isna() | df["product_id"].isna()]
    if not null_keys.empty:
        rejected_parts.append(_tag_rejected(null_keys, "null_key_column"))

    non_null = df.dropna(subset=["order_id", "customer_id", "product_id"]).copy()
    dupes = non_null[non_null.duplicated(subset=["order_id"], keep="first")]
    if not dupes.empty:
        rejected_parts.append(_tag_rejected(dupes, "duplicate_order_id"))

    deduped = non_null.drop_duplicates(subset=["order_id"], keep="first").copy()
    deduped["quantity"] = pd.to_numeric(deduped["quantity"], errors="coerce")
    deduped["order_date"] = pd.to_datetime(deduped["order_date"], errors="coerce").dt.strftime("%Y-%m-%d")

    valid_mask = (
        deduped["quantity"].notna()
        & (deduped["quantity"] > 0)
        & deduped["order_date"].notna()
        & (deduped["status"].str.lower() == "completed")
        & (deduped["customer_id"].isin(valid_customer_ids))
        & (deduped["product_id"].isin(valid_product_ids))
    )
    invalid = deduped[~valid_mask]
    if not invalid.empty:
        rejected_parts.append(_tag_rejected(invalid, "failed_business_or_fk_validation"))

    cleaned = deduped[valid_mask].copy()
    cleaned["quantity"] = cleaned["quantity"].astype(int)
    cleaned = cleaned.reset_index(drop=True)

    quarantine = pd.concat(rejected_parts, ignore_index=True) if rejected_parts else pd.DataFrame()
    return cleaned, quarantine


def transform_bronze_to_silver(storage: LakehouseStorage) -> dict[str, pd.DataFrame]:
    """Read Bronze CSVs, apply cleaning rules, quarantine bad rows, and write Silver Parquet tables."""
    customers, cust_q = clean_customers(storage.read_csv("bronze", "customers.csv"))
    products, prod_q = clean_products(storage.read_csv("bronze", "products.csv"))
    orders, ord_q = clean_orders(
        storage.read_csv("bronze", "orders.csv"),
        valid_customer_ids=set(customers["customer_id"]),
        valid_product_ids=set(products["product_id"]),
    )

    storage.write_parquet(customers, "silver", "customers.parquet")
    storage.write_parquet(products, "silver", "products.parquet")
    storage.write_parquet(orders, "silver", "orders.parquet")

    for name, q_df in [("customers", cust_q), ("products", prod_q), ("orders", ord_q)]:
        if not q_df.empty:
            storage.write_csv(q_df, "quarantine", f"{name}_rejected.csv")

    return {"customers": customers, "products": products, "orders": orders}
