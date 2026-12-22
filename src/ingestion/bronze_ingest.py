from datetime import datetime, timezone
import pandas as pd

from src.ingestion.sample_generator import generate_sample_datasets
from src.storage import LakehouseStorage


def ingest_to_bronze(
    storage: LakehouseStorage,
    datasets: dict[str, pd.DataFrame] | None = None,
) -> dict[str, str]:
    """Land raw datasets into the Bronze layer with ingestion audit columns."""
    datasets = datasets or generate_sample_datasets()
    ingested_at = datetime.now(timezone.utc).isoformat()
    paths: dict[str, str] = {}

    for name, df in datasets.items():
        bronze_df = df.copy()
        bronze_df["_ingested_at"] = ingested_at
        bronze_df["_source_system"] = "ecommerce_raw"
        paths[name] = storage.write_csv(bronze_df, layer="bronze", relative_path=f"{name}.csv")

    return paths
