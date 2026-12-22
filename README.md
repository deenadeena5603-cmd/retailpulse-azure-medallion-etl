# RetailPulse — Azure Medallion Lakehouse & Analytics Pipeline

A standalone, production-style **Data Engineering** project implementing the **Medallion Architecture (`Bronze -> Silver -> Quarantine -> Gold`)** on **Azure Data Lake Storage Gen2 (ADLS Gen2)**, **Azure SQL**, **Azure Key Vault**, and **Azure Data Factory**, provisioned via **Azure Bicep**.

![RetailPulse CI](https://img.shields.io/badge/CI-GitHub%20Actions-blue)
![Python](https://img.shields.io/badge/Python-3.10%2B-green)
![Azure](https://img.shields.io/badge/Cloud-Microsoft%20Azure-0078D4)

---

## Architecture

```text
Raw E-Commerce Data (CSV)
        │
        ▼
  [ Bronze Layer ]  ──► Raw CSVs + audit columns (_ingested_at, _source_system)
        │
        ├──► [ Quarantine Layer ] ──► Invalid/duplicate rows + _rejection_reason
        ▼
  [ Silver Layer ]  ──► Cleaned, deduplicated, schema-enforced Parquet
        │
        ▼
  [ Quality Gate ]  ──► PK uniqueness, non-null, positive amounts, FK integrity
        │
        ▼
  [  Gold Layer  ]  ──► Star Schema Parquet (dim_customer, dim_product, fact_sales, agg_daily_revenue)
        │               + SQL Analytical Views (vw_customer_lifetime_value, vw_product_performance, vw_regional_sales)
        ▼
  SQLite (local) / Azure SQL Database (cloud)
```

---

## Project Structure

```text
azure-medallion-etl/
├── .github/workflows/ci.yml        # GitHub Actions CI (pytest + pipeline smoke test)
├── docs/                           # Place Azure Portal screenshots here (e.g., azure-containers.png)
├── infra/main.bicep                # Bicep IaC (ADLS Gen2, Key Vault, Azure SQL, Data Factory)
├── sql/
│   ├── schema.sql                  # Azure SQL Star Schema DDL
│   └── views.sql                   # Analytical Gold SQL views
├── src/
│   ├── config.py                   # Pydantic settings (local / azure)
│   ├── storage.py                  # Unified storage client (Local FS & ADLS Gen2)
│   ├── run_pipeline.py             # End-to-end orchestrator
│   ├── ingestion/
│   │   ├── sample_generator.py     # Raw dataset generator with intentional dirty records
│   │   └── bronze_ingest.py        # Bronze layer ingestion
│   ├── transformations/
│   │   └── silver_transform.py     # Cleaning, deduplication & Quarantine routing
│   ├── quality/
│   │   └── checks.py               # Automated Silver data quality assertions
│   └── serving/
│       ├── gold_model.py           # Star schema builder & SQLite loader
│       └── report.py               # Gold KPI summary CLI report
├── tests/test_pipeline.py          # End-to-end pytest suite
├── .env.example
├── pytest.ini
└── requirements.txt
```

---

## Quick Start (Local)

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# Run the end-to-end Medallion pipeline
.\.venv\Scripts\python.exe -m src.run_pipeline

# Print Gold KPI report (Customer LTV, Product Performance, Regional Sales)
.\.venv\Scripts\python.exe -m src.serving.report

# Run automated tests
.\.venv\Scripts\pytest.exe -v
```

---

## Deploy to Azure (Bicep + ADLS Gen2)

1. **Log in & create Resource Group:**
   ```powershell
   az login
   az group create --name rg-retailpulse-dev --location eastasia
   ```
2. **Deploy infrastructure (`ADLS Gen2`, `Key Vault`, `Azure SQL`, `Data Factory`):**
   ```powershell
   az deployment group create `
     --resource-group rg-retailpulse-dev `
     --template-file infra/main.bicep `
     --parameters sqlAdminPassword="YourStrongPassword123!"
   ```
3. **Connect pipeline to ADLS Gen2 & run:**
   ```powershell
   $sa = az storage account list -g rg-retailpulse-dev --query "[0].name" -o tsv
   $cs = az storage account show-connection-string -g rg-retailpulse-dev -n $sa --query connectionString -o tsv
   @("STORAGE_BACKEND=azure", "AZURE_STORAGE_CONNECTION_STRING=$cs") | Set-Content -Path .env -Encoding utf8

   .\.venv\Scripts\python.exe -m src.run_pipeline
   ```

---

## Live Azure Deployment Proof

### 1. Azure Resource Group (`rg-retailpulse-dev` — Bicep Deployment)
![Azure Resource Group](docs/azure-resource-group.jpg)

### 2. ADLS Gen2 Medallion Containers (`bronze`, `silver`, `quarantine`, `gold`)
![Azure ADLS Gen2 Medallion Containers](docs/azure-containers.png)

### 3. Gold Star-Schema Parquet Files
![Azure Gold Parquet Files](docs/azure-gold-files.png)

### 4. Quarantine Dead-Letter Files (`_rejection_reason`)
![Azure Quarantine Rejected CSVs](docs/azure-quarantine-files.png)

### 5. Automated Tests & Gold KPI Report
![Pipeline Tests and KPI Report](docs/pipeline-kpi-report.png)
