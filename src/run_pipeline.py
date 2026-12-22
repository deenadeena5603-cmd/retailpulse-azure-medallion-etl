from pathlib import Path

from src.config import get_settings
from src.ingestion.bronze_ingest import ingest_to_bronze
from src.quality.checks import validate_silver_tables
from src.serving.gold_model import build_gold_tables, load_gold_to_sqlite
from src.storage import LakehouseStorage
from src.transformations.silver_transform import transform_bronze_to_silver


def run_pipeline() -> dict:
    """Execute the full Bronze -> Silver -> Quality -> Gold pipeline."""
    settings = get_settings()
    storage = LakehouseStorage(settings)

    bronze_paths = ingest_to_bronze(storage)
    silver_tables = transform_bronze_to_silver(storage)
    quality_results = validate_silver_tables(silver_tables)

    failed = [r for r in quality_results if not r.passed]
    if failed:
        raise RuntimeError(f"Data quality checks failed: {failed}")

    gold_tables = build_gold_tables(storage)
    db_path = settings.local_data_dir / "gold" / "analytics.db"
    sqlite_path = load_gold_to_sqlite(gold_tables, Path(db_path))

    return {
        "bronze_files": bronze_paths,
        "quality_summary": {r.table: r.row_count for r in quality_results},
        "gold_row_counts": {k: len(v) for k, v in gold_tables.items()},
        "sqlite_db": sqlite_path,
    }


if __name__ == "__main__":
    summary = run_pipeline()
    print("Pipeline completed successfully:")
    for key, value in summary.items():
        print(f"  {key}: {value}")
