# Data Quality & Validation Audit Report

This report documents automated validation results executed directly against the repository's base dataset and all 5 scraped expansion batches using `etl/pipeline/etl/extract.py` and `etl/pipeline/etl/validation.py`.

## 1. Combined Catalog Summary

| Dataset Scope | Files | Raw Rows | Accepted | Quarantined | Countries | Cities | Distinct Cuisines | Geolocated | Mean Rated Score |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Base Catalog** | 1 | 9,550 | 9,550 | 0 | 15 | 141 | 145 | 9,053 *(94.8%)* | 3.44 / 5.0 |
| **Expansion Batches** | 5 | 2,003 | 2,000 | 3 | 10 | 32 | — | 2,000 *(100.0%)* | 4.31 / 5.0 |
| **Combined Valid** | **6** | **11,553** | **11,550** | **3** | **25** | **173** | **323** | **11,053 *(95.7%)*** | **3.62 / 5.0** |

## 2. File Inventory & Checksums

| File | Bytes | SHA-256 Prefix | Rows | Valid | Quarantined |
| :--- | ---: | :--- | ---: | ---: | ---: |
| `etl/data/raw/zomato_cleaned.csv` | 2,175,292 | `f00c5c9edcbe` | 9,550 | 9,550 | 0 |
| `etl/data/scraped_batches/scraped_batch_1_egypt.csv` | 101,647 | `088edb933f98` | 401 | 400 | 1 |
| `etl/data/scraped_batches/scraped_batch_2_saudi_jordan.csv` | 97,631 | `e154c49e273d` | 401 | 400 | 1 |
| `etl/data/scraped_batches/scraped_batch_3_italy_spain.csv` | 91,356 | `6b318b9cc9eb` | 400 | 400 | 0 |
| `etl/data/scraped_batches/scraped_batch_4_france_germany.csv` | 81,464 | `4ced6af61711` | 351 | 350 | 1 |
| `etl/data/scraped_batches/scraped_batch_5_japan_morocco_lebanon.csv` | 101,226 | `d0a355c3b748` | 450 | 450 | 0 |

> Full SHA-256 for `zomato_cleaned.csv`: `f00c5c9edcbe8f741772f5bc983d988d6d05b4ea63a22ef5652fc8319ee81655` (restored verbatim from git commit `fc01125^` after an accidental web rename replaced `zomato_cleaned.csv` with an empty 2-byte `zomato.csv`).

## 3. Base Dataset Validation Findings (`zomato_cleaned.csv`)

| Severity | Issue Type | Count | Pipeline Action |
| :--- | :--- | ---: | :--- |
| `WARNING` | `MISSING_COORDINATES` | 497 | Accepted; paired NULLs preserved as SQL `NULL` in `locations` (all in India) |
| `INFO` | `MISSING_CUISINES` | 9 | Accepted; 0 rows linked in `restaurant_cuisines` |
| `INFO` | `DUPLICATE_CUISINE_IN_ROW` | 5 | Accepted; deduplicated during Silver transformation |
| `ERROR` | Schema / Domain Violations | 0 | None |
| `CRITICAL` | Missing / Invalid Restaurant ID | 0 | None |

Exact duplicate rows: **0** · Duplicate `Restaurant ID`s: **0**.

## 4. Quarantined Records in Scraped Expansion Batches

All 5 batches contain **zero** overlapping `Restaurant ID`s (`2,003` unique IDs). Exactly **3** records are rejected by Silver validation—each is an intentional QA quarantine test row:

| Batch File | Row | Restaurant ID | Restaurant Name | Rejection Reason |
| :--- | ---: | ---: | :--- | :--- |
| `scraped_batch_1_egypt.csv` | 402 | `90002001` | Quarantine Test Bistro Cairo | `Invalid or negative Average Cost for two '-50'` |
| `scraped_batch_2_saudi_jordan.csv` | 402 | `90002002` | Quarantine Test Grill Riyadh | `Invalid Aggregate rating '6.5' (expected 0.0..5.0)` |
| `scraped_batch_4_france_germany.csv` | 352 | `90002003` | Quarantine Test Cafe Paris | `Incomplete coordinate pair (Longitude='2.352200', Latitude='')` |

## 5. Known Integration Note — Expansion Country Codes

The 5 scraped batches introduce **10 new country codes** absent from `Country-Code.xlsx` and `database/zomato_restaurant_explorer.sql`:

`20` (Egypt), `33` (France), `34` (Spain), `39` (Italy), `49` (Germany), `81` (Japan), `212` (Morocco), `961` (Lebanon), `962` (Jordan), `966` (Saudi Arabia).

Because `countries.country_name` is `NOT NULL` with no default value in MySQL 8.0, `load_silver.py::_load_countries` (which inserts only `country_code`) cannot insert brand-new country rows on its own under strict mode. **Run `etl/sql/migrations/003_seed_expansion_countries.sql` before ingesting the expansion batches into MySQL.**

## 6. Rating Tiers & Price Range Breakdown (11,550 Valid Records)

| Rating Tier | Count | Share |
| :--- | ---: | ---: |
| Average | 3,752 | 32.5% |
| Good | 2,289 | 19.8% |
| Very Good | 2,224 | 19.3% |
| Not rated (`0.0`) | 2,147 | 18.6% |
| Excellent | 952 | 8.2% |
| Poor | 186 | 1.6% |

| Price Range | Count | Share |
| :--- | ---: | ---: |
| Tier 1 (Budget) | 4,792 | 41.5% |
| Tier 2 (Moderate) | 4,372 | 37.9% |
| Tier 3 (Upscale) | 1,759 | 15.2% |
| Tier 4 (Fine Dining) | 627 | 5.4% |

## 7. Silver & Gold Baseline Reconciliation (9,550-Row SQLite E2E)

| Layer | Object | Expected Rows | Verified Status |
| :--- | :--- | ---: | :---: |
| Silver | `stg_zomato_cleaned` | 9,550 | Verified via `pytest` |
| Silver | `countries` | 15 | Verified via `pytest` |
| Silver | `cities` | 141 | Verified via `pytest` |
| Silver | `locations` | 9,453 | Verified via `pytest` |
| Silver | `rating_tiers` | 6 | Verified via `pytest` |
| Silver | `restaurants` | 9,550 | Verified via `pytest` |
| Silver | `cuisines` | 145 | Verified via `pytest` |
| Silver | `restaurant_cuisines` | 19,703 | Verified via `pytest` |
| Gold | `v_restaurant_explorer` (preserved) | 9,550 | Verified via `pytest` |
| Gold | `gold_restaurant_search` | 9,550 | Verified via `pytest` |
| Gold | `gold_city_restaurant_stats` | 141 | Verified via `pytest` |
| Gold | `gold_country_restaurant_stats` | 15 | Verified via `pytest` |
| Gold | `gold_cuisine_stats` | 145 | Verified via `pytest` |
| Gold | `gold_price_range_stats` | 4 | Verified via `pytest` |
| Gold | `gold_rating_distribution` | 33 | Verified via `pytest` |
| Gold | `gold_geographic_coverage` | 141 | Verified via `pytest` |
