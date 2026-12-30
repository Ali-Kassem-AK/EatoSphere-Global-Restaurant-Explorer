-- ============================================================================
-- Migration 003 (Optional Additive Seed): Expansion Batch Country Codes
-- Target Database: zomato_restaurant_explorer (MySQL 8.0+ / InnoDB / utf8mb4)
-- Purpose: Seeds the 10 additional ITU/ISO country codes introduced by the
--          5 scraped expansion batches under etl/data/scraped_batches/ so
--          Silver loading succeeds under strict mode (countries.country_name
--          is NOT NULL with no default).
-- Safety: Strictly idempotent (INSERT IGNORE). Does not modify existing rows.
-- ============================================================================

INSERT IGNORE INTO countries (country_code, country_name)
VALUES
    (20,  'Egypt'),          -- scraped_batch_1_egypt.csv
    (33,  'France'),         -- scraped_batch_4_france_germany.csv
    (34,  'Spain'),          -- scraped_batch_3_italy_spain.csv
    (39,  'Italy'),          -- scraped_batch_3_italy_spain.csv
    (49,  'Germany'),        -- scraped_batch_4_france_germany.csv
    (81,  'Japan'),          -- scraped_batch_5_japan_morocco_lebanon.csv
    (212, 'Morocco'),        -- scraped_batch_5_japan_morocco_lebanon.csv
    (961, 'Lebanon'),        -- scraped_batch_5_japan_morocco_lebanon.csv
    (962, 'Jordan'),         -- scraped_batch_2_saudi_jordan.csv
    (966, 'Saudi Arabia');   -- scraped_batch_2_saudi_jordan.csv

INSERT IGNORE INTO etl_schema_migrations (migration_version, migration_name)
VALUES ('003', 'seed_expansion_countries');
