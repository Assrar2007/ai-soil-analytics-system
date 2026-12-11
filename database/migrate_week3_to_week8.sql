-- Upgrade a database created by the Week 1-3 version of this project to the
-- Week 8 schema, keeping the data already in it.
--
-- WHY THIS FILE EXISTS
-- The application calls SQLAlchemy's create_all() at start-up, which creates
-- any table that is MISSING. It never adds a column to a table that already
-- exists. So a Week 1-3 database gets the new `farms` table automatically and
-- then fails on every soil test query, because `soil_tests.farm_id` is not
-- there. This script adds what create_all cannot.
--
-- HOW TO RUN IT
--   psql -U soil_user -d soil_analytics -f database/migrate_week3_to_week8.sql
--
-- It is safe to run more than once: every statement is guarded, so running it
-- on an already-migrated database changes nothing and reports no error.
--
-- If you would rather start clean (this is demonstration data, after all),
-- drop the database and let the application rebuild it instead:
--   DROP DATABASE soil_analytics;  CREATE DATABASE soil_analytics OWNER soil_user;
-- then start the app, which creates the whole schema on first connection.

BEGIN;

-- 1. The farms table (Week 4). create_all() would also make this, but having
--    it here means the script works on its own, in the right order for the
--    foreign key below.
CREATE TABLE IF NOT EXISTS farms (
    id                SERIAL PRIMARY KEY,
    farmer_id         INTEGER      NOT NULL REFERENCES farmers (id) ON DELETE CASCADE,
    name              VARCHAR(80)  NOT NULL,
    village           VARCHAR(80),
    district          VARCHAR(80),
    state             VARCHAR(80),
    area_acres        NUMERIC(10,2),
    soil_type         VARCHAR(40),
    irrigation_source VARCHAR(40),
    notes             TEXT,
    created_at        TIMESTAMPTZ  NOT NULL DEFAULT now(),
    updated_at        TIMESTAMPTZ  NOT NULL DEFAULT now(),
    CONSTRAINT uq_farms_farmer_name UNIQUE (farmer_id, name),
    CONSTRAINT ck_farms_area CHECK (area_acres IS NULL OR (area_acres > 0 AND area_acres <= 100000))
);
CREATE INDEX IF NOT EXISTS ix_farms_farmer ON farms (farmer_id);

-- 2. Link soil tests to a farm (Week 4). Nullable, and ON DELETE SET NULL, so
--    deleting a farm never destroys the soil tests recorded against it.
--    Existing rows get NULL, which the application shows as "not linked".
ALTER TABLE soil_tests ADD COLUMN IF NOT EXISTS farm_id INTEGER;

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'soil_tests_farm_id_fkey') THEN
        ALTER TABLE soil_tests
            ADD CONSTRAINT soil_tests_farm_id_fkey
            FOREIGN KEY (farm_id) REFERENCES farms (id) ON DELETE SET NULL;
    END IF;
END $$;

CREATE INDEX IF NOT EXISTS ix_soil_tests_farm ON soil_tests (farm_id);

-- 3. The GrabCut output (Week 3 late / Week 4).
--
--    Images uploaded by the old version were processed before background
--    removal existed, so there is no segmented file on disk for them. They are
--    given an empty filename rather than being pointed at the processed image,
--    because claiming a background-removed version exists when it does not
--    would be a lie told by the data. Asking for that variant on an old image
--    returns 404; new uploads are unaffected.
ALTER TABLE soil_images ADD COLUMN IF NOT EXISTS segmented_filename VARCHAR(255);
UPDATE soil_images SET segmented_filename = '' WHERE segmented_filename IS NULL;
ALTER TABLE soil_images ALTER COLUMN segmented_filename SET NOT NULL;

COMMIT;

-- Check the result: expect farmers 7, farms 12, soil_tests 15, soil_images 19.
SELECT table_name, count(*) AS columns
FROM information_schema.columns
WHERE table_schema = 'public'
GROUP BY table_name
ORDER BY table_name;
