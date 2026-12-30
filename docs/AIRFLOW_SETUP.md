# Apache Airflow Setup & Deployment Guide

This guide covers installing, configuring, verifying, and running the **Apache Airflow 3.4.0 (Python 3.11)** orchestration layer (`airflow/`) for the [EatoSphere-Global-Restaurant-Explorer](https://github.com/Ali-Kassem-AK/EatoSphere-Global-Restaurant-Explorer) repository.

---

## 1. Prerequisites & Supported OS / Runtime

- **Selected Runtime:** **Apache Airflow 3.4.0** on **Python 3.11** (using the official [Airflow 3.4.0 constraints](https://raw.githubusercontent.com/apache/airflow/constraints-3.4.0/constraints-3.11.txt)).
- **Supported Operating Systems:**
  - **Linux (Ubuntu 22.04/24.04, Debian, RHEL):** Native Docker Engine + Docker Compose v2, or isolated Python 3.11 virtual environment.
  - **Windows 10/11:** **Docker Desktop with WSL2 backend** (Linux containers) or **WSL2 Ubuntu** (native Windows is not supported by Apache Airflow).
  - **macOS:** Docker Desktop with Linux containers.
- **Prerequisites:**
  - Repository checkout containing `etl/`, `airflow/`, and `database/zomato_restaurant_explorer.sql`.
  - Target MySQL 8.0+ instance initialized with `database/zomato_restaurant_explorer.sql` (do **not** re-run it against a populated database—it begins with `DROP DATABASE IF EXISTS`).
  - If ingesting any batch from `etl/data/scraped_batches/`, first apply `etl/sql/migrations/003_seed_expansion_countries.sql`.

---

## 2. Installing & Starting Airflow

### Option A: Docker Compose (Recommended)

```bash
cd airflow
cp .env.example .env
```

On Linux/WSL2, set `AIRFLOW_UID`, generate a Fernet key and JWT secret, and confirm `ETL_PROJECT_HOST_PATH=../etl`:

```bash
echo "AIRFLOW_UID=$(id -u)" >> .env
python3 -c "from cryptography.fernet import Fernet; print('AIRFLOW_FERNET_KEY=' + Fernet.generate_key().decode())"
python3 -c "import secrets; print('AIRFLOW_JWT_SECRET=' + secrets.token_urlsafe(32))"
```

Build and start the stack (`airflow-postgres`, `airflow-apiserver`, `airflow-scheduler`, `airflow-dag-processor`, `airflow-triggerer`):

```bash
docker compose build
docker compose up airflow-init
docker compose up -d
```

The Airflow UI/API is bound strictly to `http://127.0.0.1:8080`.

### Option B: Native Linux / WSL2 Virtual Environment

```bash
python3.11 -m venv ~/airflow_venv
source ~/airflow_venv/bin/activate
pip install --upgrade pip
pip install "apache-airflow==3.4.0" -r airflow/requirements-airflow.txt \
  --constraint "https://raw.githubusercontent.com/apache/airflow/constraints-3.4.0/constraints-3.11.txt"

export AIRFLOW_HOME=~/airflow
export ETL_PROJECT_ROOT="$(pwd)/etl"
export PYTHONPATH="${ETL_PROJECT_ROOT}:$(pwd)/airflow/include:${PYTHONPATH}"
mkdir -p "${AIRFLOW_HOME}/dags"
cp airflow/dags/global_restaurant_explorer_etl_dag.py "${AIRFLOW_HOME}/dags/"
airflow db migrate
```

---

## 3. How Airflow Accesses ETL Code, SQL & Data

- `airflow/docker-compose.yaml` mounts `../etl` into `/opt/airflow/etl_project`, sets `ETL_PROJECT_ROOT=/opt/airflow/etl_project`, and puts `/opt/airflow/etl_project:/opt/airflow/include` on `PYTHONPATH`.
- All tasks resolve `data/raw/zomato_cleaned.csv`, `sql/migrations/*.sql`, and `pipeline.etl.*` deterministically relative to `ETL_PROJECT_ROOT`.
- No code, SQL dumps, or CSV files are duplicated inside `airflow/`.

---

## 4. Configuring the MySQL Airflow Connection

Create an Airflow Connection named `mysql_zomato_explorer`:

```bash
docker compose exec airflow-scheduler airflow connections add mysql_zomato_explorer \
  --conn-type mysql \
  --conn-host host.docker.internal \
  --conn-port 3306 \
  --conn-schema zomato_restaurant_explorer \
  --conn-login <DB_USER> \
  --conn-password <DB_PASSWORD>
```

*(On native Linux hosts where MySQL runs directly on the host, pass the host LAN IP or Docker bridge gateway IP instead of `host.docker.internal`, or attach both containers to a shared Docker network.)*

---

## 5. Key Non-Secret Environment Variables

- `ETL_PROJECT_HOST_PATH`: Default `../etl`.
- `ETL_SOURCE_CSV`: Default `data/raw/zomato_cleaned.csv` (resolved relative to `ETL_PROJECT_ROOT`).
- `AIRFLOW_ETL_SCHEDULE`: Blank by default (manual-only). Set to `@daily` or a cron expression to enable scheduled runs.
- `STORAGE_BACKEND`: `local` (default) or `azure`.
- `AZURE_STORAGE_CONTAINER`: Default `bronze-zomato`.

---

## 6. Verification & Manual Triggers

```bash
# Confirm zero DAG import errors
docker compose exec airflow-dag-processor airflow dags list-import-errors

# Confirm registration & task graph
docker compose exec airflow-scheduler airflow dags list | grep global_restaurant_explorer_etl
docker compose exec airflow-scheduler airflow tasks list global_restaurant_explorer_etl --tree

# Dry-run validation (no DB or Bronze writes)
docker compose exec airflow-scheduler airflow dags trigger global_restaurant_explorer_etl \
  --conf '{"dry_run": true}'

# Full manual run
docker compose exec airflow-scheduler airflow dags unpause global_restaurant_explorer_etl
docker compose exec airflow-scheduler airflow dags trigger global_restaurant_explorer_etl

# Run Airflow unit & DAG structure tests locally (no Airflow install required)
pytest airflow/tests -v
```

---

## 7. Common Issues

- **`Could not locate ETL project root`**: Confirm `ETL_PROJECT_HOST_PATH` in `airflow/.env` points to `../etl` (the folder containing `pipeline/etl/`).
- **`Core database schema incomplete`**: Bootstrap MySQL once using `database/zomato_restaurant_explorer.sql`.
- **`countries.country_name` strict-mode error**: When ingesting any expansion CSV in `etl/data/scraped_batches/`, run `etl/sql/migrations/003_seed_expansion_countries.sql` first.

---

## 8. Stopping Local Services

```bash
# Stop containers, keep volumes
docker compose down

# Stop containers AND remove local Airflow metadata volumes
docker compose down -v
```
