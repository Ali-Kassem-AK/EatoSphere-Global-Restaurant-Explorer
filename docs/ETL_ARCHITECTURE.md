# Global Restaurant Explorer Platform — ETL Architecture

**Project:** [EatoSphere-Global-Restaurant-Explorer](https://github.com/Ali-Kassem-AK/EatoSphere-Global-Restaurant-Explorer)  
**Target Database:** `zomato_restaurant_explorer` (MySQL 8.0+ / InnoDB / `utf8mb4`)  
**Base Source Dataset:** `etl/data/raw/zomato_cleaned.csv` (`9,550` rows, `21` columns)  
**Expansion Batches:** `etl/data/scraped_batches/*.csv` (`2,000` valid rows + `3` QA quarantine test rows)  
**Architecture:** Medallion Pattern (`Bronze → Silver → Gold`) integrated non-destructively with the normalized 3NF schema

## 1. Medallion Layers Overview

The pipeline ingests restaurant CSV datasets into immutable Bronze storage, validates and transforms records with Pandas in the Silver layer, loads the 8-table MySQL 8.0 schema idempotently inside atomic transactions, and refreshes 7 Gold analytical views alongside the preserved `v_restaurant_explorer` view.

| Layer | Implementation | Key Objects |
| :--- | :--- | :--- |
| **Bronze** | Immutable raw CSV snapshots + SHA-256 checksums + `metadata.json` | `etl/data/bronze/zomato/YYYY/MM/DD/batch_<UUID>/`, `etl_ingestion_batches` |
| **Silver** | Pandas cleaning, validation, quarantine, and dependency-aware idempotent loading | `stg_zomato_cleaned`, `countries`, `cities`, `locations`, `rating_tiers`, `restaurants`, `cuisines`, `restaurant_cuisines`, `etl_data_quality_issues`, `etl_quarantine_records` |
| **Gold** | Application-facing & analytical MySQL 8.0 views (`CREATE OR REPLACE VIEW`) | `v_restaurant_explorer` (preserved), `gold_restaurant_search`, `gold_city_restaurant_stats`, `gold_country_restaurant_stats`, `gold_cuisine_stats`, `gold_price_range_stats`, `gold_rating_distribution`, `gold_geographic_coverage` |

## 2. Database Safety & Schema Integration

- **Zero Destructive Operations:** The ETL never executes `DROP DATABASE`, `TRUNCATE`, or `database/zomato_restaurant_explorer.sql`.
- **Preflight Verification:** Before loading, `DatabaseManager.preflight_verify_core_schema()` confirms all 8 core tables exist.
- **Additive Migrations:**
  - `etl/sql/migrations/001_create_etl_metadata.sql`: Creates metadata, stage run, DQ issue, and quarantine tables (`CREATE TABLE IF NOT EXISTS`).
  - `etl/sql/migrations/002_create_gold_views.sql`: Creates/replaces 7 Gold analytical views (`CREATE OR REPLACE VIEW`).
  - `etl/sql/migrations/003_seed_expansion_countries.sql`: Optional idempotent `INSERT IGNORE` seed for the 10 expansion country codes introduced by `etl/data/scraped_batches/`.
- **Generated Column Safety:** `load_silver.py` never inserts into or updates `locations.location_hash` on MySQL (`STORED GENERATED` column), matching locations deterministically via SHA-256 fingerprint (`IFNULL(..., 'NULL')`).

## 3. Bronze Storage Backends (Local & Azure)

Local Bronze snapshots are stored immutably under:

```text
etl/data/bronze/zomato/YYYY/MM/DD/batch_<UUID>/
├── zomato_cleaned.csv
└── metadata.json
```

`LocalBronzeStorage` raises `FileExistsError` if a batch directory already exists and never mutates the original source file. Setting `STORAGE_BACKEND=azure` activates `etl/pipeline/storage/azure_blob_storage.py` (`AzureBlobBronzeStorage`), using `azure-storage-blob` (`BlobServiceClient`) with environment-based credentials (`AZURE_STORAGE_CONNECTION_STRING` or `AZURE_STORAGE_ACCOUNT_URL` + `DefaultAzureCredential`).

## 4. Silver Cleaning, Validation & Quarantine Rules

- **Schema Verification (`extract.py`):** Reads all 21 columns strictly as strings (`keep_default_na=False`) and rejects missing or unexpected columns before transformation.
- **Missing Values:** Paired missing `Longitude`/`Latitude` (`497` rows in base) are logged as `WARNING` (`MISSING_COORDINATES`) and preserved as SQL `NULL`. Missing `Cuisines` (`9` rows in base) are logged as `INFO` (`MISSING_CUISINES`) and preserved with 0 rows in `restaurant_cuisines`. Half-missing coordinate pairs are quarantined as `ERROR`.
- **Boolean Standardization:** `'Yes' → 1`, `'No' → 0` for `has_table_booking`, `has_online_delivery`, `is_delivering_now`, and `switch_to_order_menu`; staging retains `'Yes'`/`'No'`. Any other value is quarantined.
- **Numeric & Domain Checks:** Enforces positive `Restaurant ID` and `Country Code`, `Longitude ∈ [-180, 180]`, `Latitude ∈ [-90, 90]`, `Price range ∈ {1,2,3,4}`, `Aggregate rating ∈ [0.0, 5.0]` (preserving `0.0` as `Not rated`), non-negative `Average Cost for two` and `Votes`, and verified `rating_color ↔ rating_text` pairs.
- **Cuisine Splitting:** Splits comma-separated cuisines, trims whitespace, preserves non-ASCII characters, drops empties, and deduplicates intra-row duplicates (logged as `INFO`).
- **Quarantine Routing:** Rejected rows are written both to `etl/data/quarantine/quarantine_batch_<UUID>.jsonl` and `etl_quarantine_records` (full JSON payload + rejection reason).

## 5. Idempotency & Incremental Processing

- **Source Checksum Tracking:** `etl_ingestion_batches` records `source_file_hash` (SHA-256). Re-running an identical file detects the prior successful batch, skips duplicating the Bronze copy (unless `--force` is passed), reconciles Silver without creating duplicates, and reports `inserted=0, updated=0, unchanged=9550`.
- **Incremental Updates & Cuisine Sync:** Matching by `restaurant_id`, new restaurants are inserted, modified rows are updated in place, and `restaurant_cuisines` removes stale associations and inserts new associations within the same transaction. Absent restaurants are never deleted by default.

## 6. Setup & CLI Execution Commands

```bash
cd etl
python -m venv .venv
source .venv/bin/activate        # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env             # Fill in DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD
```

### Apply SQL Bootstrap & Additive Migrations

```bash
# Fresh database setup ONLY (contains DROP DATABASE IF EXISTS)
mysql -u <user> -p < ../database/zomato_restaurant_explorer.sql

# Additive migrations
mysql -u <user> -p zomato_restaurant_explorer < sql/migrations/001_create_etl_metadata.sql
mysql -u <user> -p zomato_restaurant_explorer < sql/migrations/002_create_gold_views.sql

# Optional: seed 10 expansion countries before loading scraped_batches/*.csv
mysql -u <user> -p zomato_restaurant_explorer < sql/migrations/003_seed_expansion_countries.sql
```

### Pipeline Execution Modes

```bash
# Full Bronze -> Silver -> Gold pipeline
python -m pipeline.etl run --source data/raw/zomato_cleaned.csv --mode full

# Bronze ingestion only
python -m pipeline.etl run --source data/raw/zomato_cleaned.csv --mode bronze

# Silver validation, transformation & database load only
python -m pipeline.etl run --source data/raw/zomato_cleaned.csv --mode silver

# Refresh Gold analytical views from current Silver tables
python -m pipeline.etl run --mode gold

# Validation / Dry-run (zero database writes)
python -m pipeline.etl run --source data/raw/zomato_cleaned.csv --mode validate
python -m pipeline.etl run --source data/raw/zomato_cleaned.csv --mode full --dry-run

# Force reprocessing of an already-ingested checksum
python -m pipeline.etl run --source data/raw/zomato_cleaned.csv --mode full --force
```

### Automated Tests

```bash
pytest tests -v
# Or stdlib unittest:
python -m unittest discover -s tests -v
```
