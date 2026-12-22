import pandas as pd


def generate_sample_datasets() -> dict[str, pd.DataFrame]:
    """Generate realistic raw e-commerce datasets with intentional data-quality issues."""
    customers = pd.DataFrame(
        [
            {"customer_id": "C001", "name": "Alice Johnson", "email": "alice@example.com", "region": "West", "signup_date": "2025-01-10"},
            {"customer_id": "C002", "name": "Bob Smith", "email": "bob@example.com", "region": "East", "signup_date": "2025-02-14"},
            {"customer_id": "C003", "name": "Charlie Lee", "email": "charlie@example.com", "region": "North", "signup_date": "2025-03-01"},
            {"customer_id": "C002", "name": "Bob Smith", "email": "bob@example.com", "region": "East", "signup_date": "2025-02-14"},  # duplicate
            {"customer_id": None, "name": "Invalid User", "email": None, "region": "South", "signup_date": "2025-03-05"},  # null PK
        ]
    )

    products = pd.DataFrame(
        [
            {"product_id": "P100", "product_name": "Azure Cloud Mug", "category": "Merch", "unit_price": 18.50},
            {"product_id": "P101", "product_name": "Wireless Keyboard", "category": "Electronics", "unit_price": 65.00},
            {"product_id": "P102", "product_name": "USB-C Hub", "category": "Electronics", "unit_price": 42.00},
            {"product_id": "P103", "product_name": "Broken Item", "category": "Misc", "unit_price": -10.00},  # negative price
        ]
    )

    orders = pd.DataFrame(
        [
            {"order_id": "O1001", "customer_id": "C001", "product_id": "P100", "quantity": 2, "order_date": "2026-01-05", "status": "completed"},
            {"order_id": "O1002", "customer_id": "C002", "product_id": "P101", "quantity": 1, "order_date": "2026-01-06", "status": "completed"},
            {"order_id": "O1003", "customer_id": "C003", "product_id": "P102", "quantity": 3, "order_date": "2026-01-06", "status": "completed"},
            {"order_id": "O1002", "customer_id": "C002", "product_id": "P101", "quantity": 1, "order_date": "2026-01-06", "status": "completed"},  # duplicate
            {"order_id": "O1004", "customer_id": "C001", "product_id": "P102", "quantity": 0, "order_date": "2026-01-07", "status": "cancelled"},  # zero qty
            {"order_id": "O1005", "customer_id": "C999", "product_id": "P101", "quantity": 1, "order_date": "bad-date", "status": "completed"},  # invalid date & FK
        ]
    )

    return {"customers": customers, "products": products, "orders": orders}
