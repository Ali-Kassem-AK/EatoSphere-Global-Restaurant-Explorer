# ETL-to-Airflow Workflow Mapping

Maps every stage of the `etl/pipeline/etl/` pipeline to its corresponding Apache Airflow task in `airflow/dags/global_restaurant_explorer_etl_dag.py` (`dag_id="global_restaurant_explorer_etl"`).

## 1. Stage-by-Stage Mapping

| Stage | Source Function / Module | Inputs | XCom Output (Small Metadata Only) | Retry-Safe? | Airflow Task ID |
| :--- | :--- | :--- | :--- | :---: | :--- |
| 1. Runtime Config & DB Check | `pipeline/etl/config.py::ETLConfig.from_env`, `database.py::DatabaseManager.test_connection` | Airflow Connection `mysql_zomato_explorer` (or env vars), DAG params | `batch_id` (UUIDv5, 36 chars), `project_root`, `source_csv_path`, `config_summary`, `db_connected` | Yes | `validate_runtime_config` |
| 2. Source, SQL & Schema Preflight | `extract.py::validate_csv_schema`, `compute_sha256`; `database.py::preflight_verify_core_schema`, `apply_etl_metadata_migration`; `metadata.py::find_successful_batch_by_hash` | `runtime_ctx`, CSV header, `sql/migrations/*.sql`, `sql/validation/*.sql` | `source_file_name`, `source_file_size`, `source_file_hash`, `schema_verified`, `duplicate_source_detected`, `prior_batch_id` | Yes | `validate_source_and_schema` |
| 3. Bronze Raw Ingestion | `extract.py::extract_csv`; `bronze.py::ingest_to_bronze`; `storage/{local,azure_blob}_storage.py`; `metadata.py::register_batch_start` | `runtime_ctx`, `source_ctx`, source CSV | `extracted_rows`, `bronze_status`, `bronze_uri`, `bronze_metadata_uri` | Yes *(handles `FileExistsError` & duplicate hash)* | `bronze_ingestion` |
| 4. Validation, Quarantine & Gate | `validation.py::validate_dataframe`; `quarantine.py::write_local_quarantine`; `metadata.py::record_dq_issues`, `record_quarantine_records` | `runtime_ctx`, `bronze_ctx`, source CSV | `accepted_rows`, `rejected_rows`, `quarantine_file`, `issues_by_severity`, `issues_by_type` | Yes *(clears prior `batch_id` rows first)* | `validate_and_quarantine` |
| 5. Silver Transform & Atomic Load | `transform.py::transform_to_silver`; `load_silver.py::load_silver_layer` | `runtime_ctx`, `validation_ctx`, source CSV | `silver_transform`, `silver_load` (`inserted`, `updated`, `unchanged`, `table_counts`) | Yes *(single transaction + upserts)* | `load_silver_layer` |
| 6. Gold Views Refresh | `build_gold.py::build_gold_views` (`sql/migrations/002_create_gold_views.sql`) | `runtime_ctx`, `silver_ctx` | `views_verified` (8 views), `query_timings_ms` | Yes *(`CREATE OR REPLACE VIEW`)* | `refresh_gold_views` |
| 7. Post-Load Reconciliation | Mirrors `sql/validation/etl_validation_queries.sql` | `runtime_ctx`, `validation_ctx`, `silver_ctx`, `gold_ctx` | `checks_passed`, `discrepancies`, `reconciled_restaurant_count` | Yes | `run_data_quality_checks` |
| 8. Batch Summary & Reports | `metadata.py::complete_batch`; `reporting.py::write_execution_reports` | Upstream metadata dicts | `batch_id`, `status`, `json_report_path`, `markdown_report_path` | Yes | `generate_pipeline_summary` |

## 2. Design Guarantees

- **Zero Logic Duplication:** The DAG delegates every stage to tested functions inside `etl/pipeline/etl/` via `airflow/include/airflow_etl_adapter.py`.
- **Zero Large XCom Payloads:** Tasks exchange only compact, JSON-serializable metadata dicts—never DataFrames or raw CSV rows.
- **Lazy Task-Time Imports:** Database connections, Airflow Hooks, Pandas, and SQLAlchemy are imported strictly inside task execution functions, never at DAG parse time.
- **Secret Redaction:** `airflow_etl_adapter.redact_secrets()` strips passwords, tokens, connection strings, and URI credentials from log output.
