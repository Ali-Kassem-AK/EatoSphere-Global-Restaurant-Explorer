# EatoSphere — Global Restaurant Explorer Platform

> An end-to-end **data engineering, analytics, orchestration, and AI-assisted dining discovery platform** uniting a Medallion ETL pipeline (`Bronze → Silver → Gold`), a normalized MySQL 8.0 warehouse, Apache Airflow 3.4.0 orchestration, and a warm editorial **Streamlit** web application styled as a *Printed Field Guide*.

![CI](https://github.com/Ali-Kassem-AK/EatoSphere-Global-Restaurant-Explorer/actions/workflows/ci.yml/badge.svg)
![License: MIT](https://img.shields.io/badge/License-MIT-EBE2D0?style=flat-square&labelColor=221C17)
![Python](https://img.shields.io/badge/Python-3.11-1D5A70?style=flat-square&logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-1.69.0-A8351F?style=flat-square&logo=streamlit&logoColor=white)
![MySQL](https://img.shields.io/badge/MySQL-8.0%2B-2E5240?style=flat-square&logo=mysql&logoColor=white)
![Airflow](https://img.shields.io/badge/Apache%20Airflow-3.4.0-6B2D50?style=flat-square&logo=apacheairflow&logoColor=white)
![Azure](https://img.shields.io/badge/Azure-App%20Service%20%26%20Blob-7A5200?style=flat-square&logo=microsoftazure&logoColor=white)

---

## Table of Contents

- [Platform Snapshot](#platform-snapshot)
- [Application Showcase](#application-showcase)
- [Architecture & System Diagrams](#architecture--system-diagrams)
- [Dataset Analytics & Insights](#dataset-analytics--insights)
- [Repository Structure](#repository-structure)
- [Technology Stack](#technology-stack)
- [Quick Start](#quick-start)
- [Configuration & Security](#configuration--security)
- [Data Quality & Expansion Batches](#data-quality--expansion-batches)
- [Testing & CI/CD](#testing--cicd)
- [Editorial Design System](#editorial-design-system)
- [Documentation Index](#documentation-index)
- [Roadmap](#roadmap)

---

## Platform Snapshot

| Metric | Base Catalog (`zomato_cleaned.csv`) | Expansion Batches (5 CSVs) | Combined Valid Catalog |
| :--- | ---: | ---: | ---: |
| **Raw Records** | 9,550 | 2,003 *(incl. 3 DQ test rows)* | 11,553 |
| **Validated Records** | 9,550 | 2,000 | **11,550** |
| **Quarantined Records** | 0 | 3 *(intentional QA rows)* | 3 |
| **Countries** | 15 | 10 *(new markets)* | **25** |
| **Cities** | 141 | 32 | **173** |
| **Distinct Cuisines** | 145 | — | **323** |
| **Geolocated Venues** | 9,053 *(94.8%)* | 2,000 *(100.0%)* | **11,053 *(95.7%)*** |
| **Mean Rated Score** | 3.44 / 5.0 | 4.31 / 5.0 | **3.62 / 5.0** |
| **Total Votes** | 1,498,644 | 10,141,715 | **11,640,359** |

**What EatoSphere delivers:**

- **8-Page Streamlit Field Guide** (`app/`): Interactive Map Explorer with Haversine nearby lookup, faceted Restaurants directory with CSV export, Destination cultural profiles, multi-stop Food Journey Planner with route plotting and `.txt` export, Saved Places + side-by-side Compare + Culinary Passport, natural-language AI Concierge, Collection Dashboard, and live ETL Pipeline Telemetry monitor.
- **Modular Medallion ETL** (`etl/`): Immutable Bronze archival (local filesystem or Azure Blob Storage) with SHA-256 idempotency, strict 21-column validation & quarantine routing, transactional 3NF Silver loading, and 8 Gold analytical SQL views.
- **Apache Airflow 3.4.0 Orchestration** (`airflow/`): Thin TaskFlow DAG (`global_restaurant_explorer_etl`) reusing `etl/pipeline/etl/` directly with zero duplicated business logic, deterministic retry-safe UUIDv5 batch IDs, lightweight XCom metadata, and secret redaction.
- **Dual-Mode Resilience**: Connects cleanly to MySQL 8.0 / Azure Database for MySQL (TLS-ready) and Groq LLM inference—or gracefully runs offline using built-in sample data and a deterministic rule-based concierge parser.

---

## Application Showcase

> Screenshots captured from the **EatoSphere — Printed Field Guide** web application.

### 1. Interactive Map Explorer (*Find a table*)
Explore venues on a clean `carto-positron` basemap color-coded by rating band, filter by restaurant name, country, city, cuisine, or rating, inspect full venue cards, jump to Google Maps directions, and discover nearby spots within a selectable straight-line Haversine radius.

![EatoSphere Map Explorer — Find a table](docs/assets/screenshots/map-explorer.jpg)

### 2. Multi-Stop Food Journey Planner
Build ordered itineraries (up to 8 stops), reorder stops with live straight-line distance legs between stops, visualize the connected route on a sticky map panel, open turn-by-turn directions, and export the itinerary as a clean text plan.

![EatoSphere Food Journey Planner](docs/assets/screenshots/food-journey-planner.png)

### 3. Saved Places & Side-by-Side Comparison
Bookmark restaurants in session, compare up to 4 places side by side with automatic highest-rating highlighting and multi-currency protection warnings, and track visited countries and cuisines in the Culinary Passport tab.

![EatoSphere Saved Places and Side-by-Side Comparison](docs/assets/screenshots/saved-compare.png)

### 4. Ask the AI Concierge
Turn natural-language dining prompts (e.g., *"Build a 2 stops food journey in Dubai"*) into Pydantic-validated structured searches, comparisons, cultural briefs, or ready-to-load itineraries—with transparent query inspection via *"How this was searched"*.

![EatoSphere AI Concierge](docs/assets/screenshots/ai-concierge.jpg)

---

## Architecture & System Diagrams

### End-to-End Platform Architecture

```mermaid
flowchart LR
    subgraph Sources["Source Data"]
        Z["Base CSV<br/>zomato_cleaned.csv<br/>(9,550 rows)"]
        CC["Country Codes<br/>Country-Code.xlsx<br/>(15 countries)"]
        SB["Expansion Batches<br/>5 scraped CSVs<br/>(2,000 valid + 3 DQ)"]
    end

    subgraph Orchestration["Orchestration (airflow/)"]
        AF["Apache Airflow 3.4.0<br/>TaskFlow DAG<br/>(8 idempotent tasks)"]
    end

    subgraph ETL["Medallion ETL (etl/)"]
        B["Bronze Layer<br/>Local FS / Azure Blob<br/>SHA-256 + metadata.json"]
        V["Validation & Quarantine<br/>21-col schema + rules<br/>JSONL + DB audit"]
        S["Silver Layer<br/>3NF Transform &<br/>Transactional Load"]
        G["Gold Layer<br/>8 Analytical &<br/>App-Serving Views"]
    end

    subgraph DB["MySQL 8.0 / Azure MySQL"]
        META[("ETL Metadata<br/>& Quarantine Tables")]
        CORE[("Staging + 7 Normalized<br/>3NF Core Tables")]
        VIEWS[("Gold Views<br/>gold_restaurant_search<br/>+ 7 analytics views")]
    end

    subgraph App["Web App (app/)"]
        UI["EatoSphere<br/>Streamlit 1.69<br/>(8 Field Guide pages)"]
        LLM["Groq API (Optional)<br/>+ Rule-Based Fallback"]
    end

    Z & CC & SB --> AF
    AF --> B --> V --> S --> G
    B --> META
    V --> META
    S --> CORE
    G --> VIEWS
    VIEWS & META --> UI
    LLM <--> UI
```

### Normalized Relational Schema (MySQL 8.0 — 3NF + ETL Metadata)

```mermaid
erDiagram
    countries ||--o{ cities : contains
    cities ||--o{ locations : has
    locations ||--o{ restaurants : hosts
    rating_tiers ||--o{ restaurants : classifies
    restaurants ||--o{ restaurant_cuisines : tagged_with
    cuisines ||--o{ restaurant_cuisines : categorizes
    etl_ingestion_batches ||--o{ etl_pipeline_runs : tracks
    etl_ingestion_batches ||--o{ etl_data_quality_issues : logs
    etl_ingestion_batches ||--o{ etl_quarantine_records : isolates

    countries {
        int country_code PK
        varchar country_name UK
    }
    cities {
        int city_id PK
        int country_code FK
        varchar city_name
    }
    locations {
        int location_id PK
        int city_id FK
        varchar address
        varchar locality
        decimal longitude
        decimal latitude
        char location_hash "STORED GENERATED"
    }
    rating_tiers {
        int rating_tier_id PK
        varchar rating_color UK
        varchar rating_text UK
    }
    restaurants {
        int restaurant_id PK
        varchar restaurant_name
        int location_id FK
        decimal average_cost_for_two
        varchar currency
        tinyint price_range
        decimal aggregate_rating
        int rating_tier_id FK
        int votes
    }
    cuisines {
        int cuisine_id PK
        varchar cuisine_name UK
    }
    restaurant_cuisines {
        int restaurant_id PK, FK
        int cuisine_id PK, FK
    }
    etl_ingestion_batches {
        char batch_id PK
        char source_file_hash
        varchar ingestion_status
        int source_row_count
        int accepted_row_count
        int rejected_row_count
    }
    etl_pipeline_runs {
        char run_id PK
        char batch_id FK
        varchar stage
        varchar status
    }
    etl_data_quality_issues {
        bigint issue_id PK
        char batch_id FK
        varchar issue_type
        varchar severity
    }
    etl_quarantine_records {
        bigint quarantine_id PK
        char batch_id FK
        json raw_record
        varchar rejection_reason
    }
```

### Apache Airflow 3.4.0 DAG Task Graph

```mermaid
flowchart TD
    T1["1. validate_runtime_config<br/>Config, UUIDv5 batch_id, DB ping"]
    T2["2. validate_source_and_schema<br/>CSV header, SQL checks, SHA-256"]
    T3["3. bronze_ingestion<br/>Immutable archive + metadata.json"]
    T4["4. validate_and_quarantine<br/>Business rules, JSONL + DB quarantine"]
    T5["5. load_silver_layer<br/>Atomic 3NF upsert + cuisine sync"]
    T6["6. refresh_gold_views<br/>CREATE OR REPLACE 8 views"]
    T7["7. run_data_quality_checks<br/>Silver vs Gold reconciliation"]
    T8["8. generate_pipeline_summary<br/>Finalize batch + JSON/MD reports"]

    T1 --> T2 --> T3 --> T4 --> T5 --> T6 --> T7 --> T8
    T1 --> T3 & T4 & T5 & T6 & T7 & T8
    T2 --> T8
    T4 --> T7 & T8
    T5 --> T7 & T8
    T6 --> T8
```

### AI Concierge Request Lifecycle

```mermaid
sequenceDiagram
    actor User
    participant UI as Concierge Page<br/>(app/ui/pages/concierge.py)
    participant NLP as NLPService<br/>(app/backend.py)
    participant Groq as Groq API<br/>(qwen/qwen3.8-27b)
    participant Val as Pydantic<br/>SearchParams / ConciergeAction
    participant Svc as RestaurantService<br/>(5-min cached Gold view)

    User->>UI: Natural-language prompt
    UI->>NLP: concierge_respond(prompt, last_results, selected)
    alt GROQ_API_KEY configured
        NLP->>Groq: Structured JSON extraction prompt
        Groq-->>NLP: JSON parameters (temp=0.0)
    else No key / API fallback
        NLP->>NLP: Deterministic rule-based parser
    end
    NLP->>Val: Strict schema validation (no raw SQL ever!)
    Val-->>NLP: Validated ConciergeAction (search/compare/itinerary/nearby/culture)
    NLP->>Svc: Parameterized DataFrame query / Haversine / profile lookup
    Svc-->>NLP: Matching DataFrame + metadata
    NLP-->>UI: Message, results, optional itinerary & engine trace
    UI-->>User: Rendered cards + "Show on map" / "Use this itinerary"
```

---

## Dataset Analytics & Insights

All charts below are generated directly from the verified repository CSVs (`etl/data/raw/zomato_cleaned.csv`, `Country-Code.xlsx`, and all 5 batches in `etl/data/scraped_batches/`), styled using EatoSphere's **Printed Field Guide** palette.

### Global Catalog Coverage & Batch Validation
Across 25 countries, India accounts for 8,651 venues in the base Zomato dataset; excluding India reveals the strong geographic balance added by the 5 scraped expansion batches (2,000 valid records across 10 new markets in MENA, Europe, and East Asia, plus 3 quarantined QA test rows).

![Global Catalog Coverage Chart](docs/assets/charts/dataset_overview.png)

### Ratings & Quality Tier Distribution
The expansion batches skew higher-rated (mean **4.31** vs. **3.44** for rated base venues) and bring over **10.1M** additional user votes, while **2,147** unrated (`0.0`) base venues are faithfully preserved as `Not rated` rather than coerced or dropped.

![Rating Distribution Chart](docs/assets/charts/rating_distribution.png)

### Culinary Diversity & Price Range Composition
Splitting and deduplicating multi-label cuisine tags yields **323 distinct cuisines** globally, led by North Indian (`3,961`), Chinese (`2,765`), Fast Food (`2,000`), Cafe (`1,014`), Mughlai (`997`), and Italian (`982`). Most venues sit in Budget (`Tier 1`) and Moderate (`Tier 2`) brackets.

![Top Cuisines and Price Range Chart](docs/assets/charts/top_cuisines_price.png)

### Geolocation Completeness & Service Adoption
**95.7%** of combined records (`11,053` of `11,550`) include valid latitude/longitude coordinates. All **497** missing coordinate pairs occur in India within the base dataset and are preserved as SQL `NULL` (logged as `WARNING`, never fabricated).

![Geolocation Completeness and Service Adoption Chart](docs/assets/charts/geo_service_coverage.png)

---

## Repository Structure

```text
EatoSphere-Global-Restaurant-Explorer/
├── .github/
│   └── workflows/
│       ├── ci.yml                              # Automated syntax + ETL & Airflow test suite
│       └── main_eatosphere-app-ak.yml          # Azure App Service deployment workflow
├── app/                                        # EatoSphere Streamlit web application
│   ├── .streamlit/
│   │   ├── config.toml                         # Printed Field Guide Streamlit theme
│   │   └── secrets.toml.example                # Safe credentials template (never commit secrets.toml)
│   ├── ui/
│   │   ├── pages/
│   │   │   ├── concierge.py                    # AI Concierge chat & itinerary handoff
│   │   │   ├── dashboard.py                    # KPI strip, country drill-down & bar charts
│   │   │   ├── destinations.py                 # Country culinary identity & top-rated tables
│   │   │   ├── journey.py                      # Ordered route planner, Haversine legs & export
│   │   │   ├── map.py                          # Interactive Map Hub & nearby radius search
│   │   │   ├── pipeline.py                     # Bronze/Silver/Gold telemetry & quarantine table
│   │   │   ├── restaurants.py                  # Faceted directory, List/Table views & CSV export
│   │   │   └── saved.py                        # Saved places, side-by-side compare & passport
│   │   ├── charts.py                           # Plotly carto-positron map & horizontal bar charts
│   │   ├── components.py                       # Escaped HTML cards, key figures & status UI
│   │   ├── state.py                            # Cached services, session state & navigation
│   │   ├── theme.py                            # Python design token constants
│   │   └── tokens.css                          # Single CSS design token source of truth
│   ├── app.py                                  # Multi-page Streamlit entry point
│   ├── backend.py                              # Pydantic schemas, MySQL/fallback & NLPService
│   └── requirements.txt                        # Web app Python dependencies
├── etl/                                        # Modular Medallion ETL pipeline
│   ├── data/
│   │   ├── raw/
│   │   │   ├── zomato_cleaned.csv              # Base catalog (9,550 rows, 21 columns)
│   │   │   └── Country-Code.xlsx               # Original 15-country lookup table
│   │   └── scraped_batches/                    # 5 expansion CSV batches (2,000 valid + 3 DQ rows)
│   │       ├── scraped_batch_1_egypt.csv
│   │       ├── scraped_batch_2_saudi_jordan.csv
│   │       ├── scraped_batch_3_italy_spain.csv
│   │       ├── scraped_batch_4_france_germany.csv
│   │       └── scraped_batch_5_japan_morocco_lebanon.csv
│   ├── pipeline/
│   │   ├── etl/                                # Extract, Bronze, Validate, Transform, Load, Gold, CLI
│   │   └── storage/                            # Pluggable Bronze backends (Local FS & Azure Blob)
│   ├── sql/
│   │   ├── migrations/
│   │   │   ├── 001_create_etl_metadata.sql     # Additive batch, run, DQ & quarantine tables
│   │   │   ├── 002_create_gold_views.sql       # 7 Gold views (+ preserved v_restaurant_explorer)
│   │   │   └── 003_seed_expansion_countries.sql# Optional idempotent seed for 10 expansion countries
│   │   └── validation/
│   │       └── etl_validation_queries.sql      # Silver vs. Gold reconciliation queries
│   ├── tests/
│   │   ├── unit/test_etl_unit.py               # Extraction, Bronze, validation & transform tests
│   │   └── integration/test_pipeline_e2e.py    # Full 9,550-row SQLite E2E + idempotency + quarantine
│   ├── .env.example                            # Non-secret ETL configuration template
│   └── requirements.txt                        # ETL runtime & test dependencies
├── airflow/                                    # Apache Airflow 3.4.0 orchestration bundle
│   ├── dags/
│   │   └── global_restaurant_explorer_etl_dag.py  # 8-task TaskFlow DAG
│   ├── include/
│   │   └── airflow_etl_adapter.py              # Lazy-import adapter, secret redaction & UUIDv5 batch IDs
│   ├── tests/
│   │   ├── test_airflow_adapters.py            # Adapter unit & retry-safety tests
│   │   ├── test_dag_import.py                  # AST zero-side-effect & DagBag import test
│   │   └── test_dag_structure.py               # Task IDs, retries & dependency edge verification
│   ├── .env.example                            # Local Docker Compose environment template
│   ├── Dockerfile                              # Custom Airflow 3.4.0 (Python 3.11) image
│   ├── docker-compose.yaml                     # LocalExecutor stack (bound to 127.0.0.1:8080)
│   └── requirements-airflow.txt                # Airflow provider & ETL runtime deps
├── database/
│   └── zomato_restaurant_explorer.sql          # Self-contained MySQL 8.0 bootstrap dump (9,550 rows)
├── docs/
│   ├── assets/
│   │   ├── charts/                             # Field Guide analytical PNG charts
│   │   └── screenshots/                        # Web app UI screenshots
│   ├── AIRFLOW_ETL_MAPPING.md                  # Stage-by-stage ETL-to-Airflow mapping
│   ├── AIRFLOW_SETUP.md                        # Docker Compose & native Airflow 3.4.0 guide
│   ├── DATA_QUALITY_REPORT.md                  # Full validation audit (base + 5 expansion batches)
│   └── ETL_ARCHITECTURE.md                     # Medallion pipeline design & CLI reference
├── .editorconfig                               # Consistent UTF-8, LF & indentation rules
├── .gitignore                                  # Consolidated secret, venv & runtime artifact ignores
├── LICENSE                                     # MIT License
├── requirements.txt                            # Root pointer (`-r app/requirements.txt`) for Azure
└── README.md
```

---

## Technology Stack

| Layer | Technologies |
| :--- | :--- |
| **Web Application** | Streamlit `1.69.0`, Plotly (`go.Scattermap`, `go.Bar`), custom CSS design tokens (`Young Serif` + `IBM Plex Sans`) |
| **Validation & AI** | Pydantic v2 (`SearchParams`, `ConciergeAction`), Groq OpenAI-compatible API (`qwen/qwen3.8-27b`), deterministic rule-based fallback |
| **Data Engineering** | Python `3.11`, Pandas, SQLAlchemy 2.x, PyMySQL, `python-dotenv`, immutable SHA-256 Bronze archival |
| **Storage & Database** | MySQL `8.0+` (InnoDB, `utf8mb4`, generated `location_hash`), SQLite 3 (offline CI mirror), Azure Blob Storage (`azure-storage-blob`, `azure-identity`) |
| **Orchestration** | Apache Airflow `3.4.0` TaskFlow SDK, Docker Compose (`LocalExecutor`, PostgreSQL 16 metadata DB) |
| **Testing & CI/CD** | `pytest` / `unittest`, GitHub Actions (`ci.yml`), Azure Web Apps Deploy (`main_eatosphere-app-ak.yml`) |

---

## Quick Start

### 1. Run the EatoSphere Web App (`app/`)

```bash
python -m venv .venv
source .venv/bin/activate        # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r app/requirements.txt

# Optional: configure MySQL + Groq locally (omit to run on offline sample data)
cp app/.streamlit/secrets.toml.example app/.streamlit/secrets.toml

streamlit run app/app.py
```

Without `DATABASE_URL`, the app boots immediately using its built-in offline sample dataset (`15` venues across 4 countries) and displays a quiet notice at the top of each page. Without `GROQ_API_KEY`, the AI Concierge uses the deterministic rule-based parser.

### 2. Initialize the MySQL 8.0 Database (`database/`)

> **Safety warning:** `database/zomato_restaurant_explorer.sql` starts with `DROP DATABASE IF EXISTS zomato_restaurant_explorer;`. Run it **only** for fresh initial setup—never against a populated production database.

```bash
# 1. Bootstrap staging + 7 normalized 3NF tables + base 9,550 rows + v_restaurant_explorer
mysql -u root -p < database/zomato_restaurant_explorer.sql

# 2. Apply additive ETL metadata & Gold views migrations
mysql -u root -p zomato_restaurant_explorer < etl/sql/migrations/001_create_etl_metadata.sql
mysql -u root -p zomato_restaurant_explorer < etl/sql/migrations/002_create_gold_views.sql

# 3. (Required before loading scraped expansion batches) Seed the 10 new country codes
mysql -u root -p zomato_restaurant_explorer < etl/sql/migrations/003_seed_expansion_countries.sql
```

### 3. Run the Medallion ETL CLI (`etl/`)

```bash
cd etl
pip install -r requirements.txt
cp .env.example .env             # Fill in DB_* credentials (or set DB_DIALECT=sqlite for local test)

# Full Bronze -> Silver -> Gold run on base dataset
python -m pipeline.etl run --source data/raw/zomato_cleaned.csv --mode full

# Dry-run validation (zero database writes)
python -m pipeline.etl run --source data/scraped_batches/scraped_batch_1_egypt.csv --mode validate

# Refresh Gold views only
python -m pipeline.etl run --mode gold

# Force re-ingestion even if SHA-256 hash matches a prior batch
python -m pipeline.etl run --source data/raw/zomato_cleaned.csv --mode full --force
```

### 4. Start Apache Airflow 3.4.0 (`airflow/`)

> Requires Docker Desktop (WSL2 on Windows) or Docker Engine + Compose v2 on Linux/macOS. See [docs/AIRFLOW_SETUP.md](docs/AIRFLOW_SETUP.md) for native Linux/WSL2 installation and Azure VM notes.

```bash
cd airflow
cp .env.example .env             # Generate AIRFLOW_FERNET_KEY and AIRFLOW_JWT_SECRET
docker compose build
docker compose up airflow-init
docker compose up -d
```

Open `http://127.0.0.1:8080` (bound strictly to localhost), inspect `global_restaurant_explorer_etl`, and trigger a manual run or dry-run (`{"dry_run": true}`).

---

## Configuration & Security

- **Zero committed secrets:** Real credentials must **never** be committed. `app/.streamlit/secrets.toml` and all `.env` files are excluded via `.gitignore`.
- **Safe local templates:** Copy `app/.streamlit/secrets.toml.example`, `etl/.env.example`, and `airflow/.env.example` for local setups.
- **No raw SQL from LLM output:** The AI Concierge validates every extracted intent and filter through Pydantic (`SearchParams` / `ConciergeAction`) and executes only parameterized backend filters—never LLM-generated SQL.
- **HTML escaping:** Every data field injected into custom HTML components in `app/ui/components.py` and page modules is sanitized with `html.escape()`.
- **Log secret redaction:** `airflow/include/airflow_etl_adapter.py` scrubs passwords, tokens, connection strings, and URI credentials before writing task logs.
- **Azure MySQL TLS:** Both `app/backend.py` (`MYSQL_SSL_CA`) and `etl/pipeline/etl/database.py` (`DB_SSL_CA` / `DB_SSL_REQUIRED`) support encrypted TLS connections to Azure Database for MySQL – Flexible Server.

---

## Data Quality & Expansion Batches

All 5 expansion batches under `etl/data/scraped_batches/` were validated with `pipeline.etl.validation.validate_dataframe`:

| File | Rows | Accepted | Quarantined | Markets Introduced |
| :--- | ---: | ---: | ---: | :--- |
| `scraped_batch_1_egypt.csv` | 401 | 400 | 1 (`INVALID_AVERAGE_COST`) | Egypt (4 cities) |
| `scraped_batch_2_saudi_jordan.csv` | 401 | 400 | 1 (`INVALID_RATING`) | Saudi Arabia (4), Jordan (2) |
| `scraped_batch_3_italy_spain.csv` | 400 | 400 | 0 | Italy (4), Spain (3) |
| `scraped_batch_4_france_germany.csv` | 351 | 350 | 1 (`INCOMPLETE_COORDINATE_PAIR`) | France (4), Germany (3) |
| `scraped_batch_5_japan_morocco_lebanon.csv` | 450 | 450 | 0 | Japan (3), Morocco (3), Lebanon (2) |

Each of the 3 quarantined records is an intentional QA test record (`Quarantine Test Bistro Cairo`, `Quarantine Test Grill Riyadh`, `Quarantine Test Cafe Paris`) verifying that invalid cost (`-50`), out-of-range rating (`6.5`), and half-missing coordinates are caught and isolated before reaching Silver tables. See [docs/DATA_QUALITY_REPORT.md](docs/DATA_QUALITY_REPORT.md) for checksums and full reconciliation details.

---

## Testing & CI/CD

### Run All Tests Locally

```bash
# Syntax verification across all 3 components
python -m compileall -q app etl/pipeline airflow/dags airflow/include

# ETL unit + full 9,550-row SQLite E2E integration tests
cd etl && pytest tests -v

# Airflow DAG AST safety, structure & adapter unit tests
cd ../airflow && pytest tests -v
```

### GitHub Actions Workflows

- **CI (`.github/workflows/ci.yml`)**: Runs on every push to `main` and every pull request — executes Python 3.11 bytecode compilation, the ETL unit & E2E integration suite, and Airflow DAG/adapter verification.
- **CD (`.github/workflows/main_eatosphere-app-ak.yml`)**: Builds and deploys to Azure App Service (`eatosphere-app-ak`) on pushes to `main`. Ensure the Azure Portal Startup Command is configured as:
  ```bash
  python -m streamlit run app/app.py --server.port 8000 --server.address 0.0.0.0 --server.headless true
  ```

---

## Editorial Design System

EatoSphere uses a warm **Printed Field Guide** theme defined once in `app/ui/tokens.css` and mirrored in `app/ui/theme.py`:

| Token | Hex | Usage |
| :--- | :---: | :--- |
| Paper | `#F5EFE3` | Page canvas background |
| Sheet | `#FFFCF5` | Elevated card & table surfaces |
| Sand | `#EBE2D0` | Sidebar rail & user message bubbles |
| Rule | `#D9CEB9` | Thin hairline dividers & table borders |
| Ink | `#221C17` | Primary typography (`Young Serif` headings, `IBM Plex Sans` body) |
| Pomegranate | `#A8351F` | Primary CTAs, active nav & selected map pin |
| Olive | `#2E5240` | High ratings (4.0+) & healthy status |
| Sea | `#1D5A70` | Route lines, stop pins, distances & focus rings |
| Ochre | `#7A5200` | Mid ratings (3.0–3.9) & quiet notices |
| Fig | `#6B2D50` | Destination hero panels |

---

## Documentation Index

| Document | Contents |
| :--- | :--- |
| [docs/ETL_ARCHITECTURE.md](docs/ETL_ARCHITECTURE.md) | Medallion layer architecture, Bronze storage backends, cleaning rules & CLI usage |
| [docs/DATA_QUALITY_REPORT.md](docs/DATA_QUALITY_REPORT.md) | Verified checksums, validation outcomes & Silver/Gold reconciliation for base + expansion batches |
| [docs/AIRFLOW_SETUP.md](docs/AIRFLOW_SETUP.md) | Docker Compose & native Airflow 3.4.0 setup, MySQL connection, troubleshooting & Azure VM notes |
| [docs/AIRFLOW_ETL_MAPPING.md](docs/AIRFLOW_ETL_MAPPING.md) | Task-by-task mapping between the 8 Airflow tasks and `etl/pipeline/etl/` functions |

---

## Roadmap

- Add currency-aware normalization (FX table) so budgets and prices can be compared fairly across countries.
- Add cultural profiles (`DESTINATION_CULTURE`) for the 10 expansion markets (Saudi Arabia, Jordan, Italy, Spain, France, Germany, Japan, Morocco, Lebanon).
- Support automatic country seeding directly inside `etl/pipeline/etl/load_silver.py` using `Country-Code.xlsx` / ISO lookup metadata.
- Add automated Playwright visual checks and optional `ruff` formatting checks to CI.

---

## License

This project is licensed under the [MIT License](LICENSE).
