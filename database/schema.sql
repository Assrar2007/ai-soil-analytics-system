-- =====================================================================
-- Soil Analytics System - PostgreSQL schema
-- Equivalent to the SQLAlchemy models in backend/app/models.py.
-- The application also creates these tables automatically on first
-- connection, so running this file manually is OPTIONAL.
--
-- Relationships
--   farmers 1 ──< farms               (ON DELETE CASCADE)
--   farmers 1 ──< soil_tests          (ON DELETE CASCADE)
--   farmers 1 ──< soil_images         (ON DELETE CASCADE)
--   farms   1 ──< soil_tests          (optional link, ON DELETE SET NULL:
--                                      deleting a farm keeps its soil tests)
--   soil_tests 1 ──< soil_images      (optional link, ON DELETE SET NULL:
--                                      deleting a test keeps its images)
--
-- Image FILES are stored on disk in STORAGE_DIR; this database stores
-- their metadata, file names, checksum, validation results,
-- preprocessing parameters, quality metrics and colour statistics.
--
-- Usage:  psql -U soil_user -d soil_analytics -f database/schema.sql
-- =====================================================================

CREATE TABLE IF NOT EXISTS farmers (
    id             SERIAL PRIMARY KEY,
    full_name      VARCHAR(120) NOT NULL,
    email          VARCHAR(254) NOT NULL UNIQUE,          -- stored in lower case
    phone          VARCHAR(20),
    location       VARCHAR(120),
    password_hash  VARCHAR(255) NOT NULL,                 -- PBKDF2-SHA256, never plain text
    created_at     TIMESTAMPTZ  NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS farms (
    id                 SERIAL PRIMARY KEY,
    farmer_id          INTEGER      NOT NULL REFERENCES farmers (id) ON DELETE CASCADE,
    name               VARCHAR(80)  NOT NULL,            -- unique per farmer
    village            VARCHAR(120),
    district           VARCHAR(120),
    state              VARCHAR(120),
    area_acres         NUMERIC(10,2),                    -- area in acres
    soil_type          VARCHAR(60),                      -- as reported by the farmer
    irrigation_source  VARCHAR(40),                      -- rainfed, canal, borewell, drip, ...
    notes              TEXT,
    created_at         TIMESTAMPTZ  NOT NULL DEFAULT now(),
    updated_at         TIMESTAMPTZ  NOT NULL DEFAULT now(),
    CONSTRAINT uq_farms_farmer_name UNIQUE (farmer_id, name),
    CONSTRAINT ck_farms_area CHECK (area_acres IS NULL OR (area_acres > 0 AND area_acres <= 100000))
);
CREATE INDEX IF NOT EXISTS ix_farms_farmer_created ON farms (farmer_id, created_at);

CREATE TABLE IF NOT EXISTS soil_tests (
    id              SERIAL PRIMARY KEY,
    farmer_id       INTEGER      NOT NULL REFERENCES farmers (id) ON DELETE CASCADE,
    farm_id         INTEGER      REFERENCES farms (id) ON DELETE SET NULL,
    sample_label    VARCHAR(80)  NOT NULL,
    field_location  VARCHAR(120),
    sample_date     DATE         NOT NULL,
    nitrogen        NUMERIC(7,2) NOT NULL,   -- available N, kg/ha
    phosphorus      NUMERIC(7,2) NOT NULL,   -- available P, kg/ha
    potassium       NUMERIC(7,2) NOT NULL,   -- available K, kg/ha
    ph              NUMERIC(4,2) NOT NULL,   -- 0-14
    organic_matter  NUMERIC(5,2) NOT NULL,   -- percent
    moisture        NUMERIC(5,2) NOT NULL,   -- percent
    notes           TEXT,
    created_at      TIMESTAMPTZ  NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ  NOT NULL DEFAULT now(),  -- set by the application on update
    CONSTRAINT ck_soil_tests_nitrogen       CHECK (nitrogen >= 0 AND nitrogen <= 2000),
    CONSTRAINT ck_soil_tests_phosphorus     CHECK (phosphorus >= 0 AND phosphorus <= 500),
    CONSTRAINT ck_soil_tests_potassium      CHECK (potassium >= 0 AND potassium <= 3000),
    CONSTRAINT ck_soil_tests_ph             CHECK (ph >= 0 AND ph <= 14),
    CONSTRAINT ck_soil_tests_organic_matter CHECK (organic_matter >= 0 AND organic_matter <= 100),
    CONSTRAINT ck_soil_tests_moisture       CHECK (moisture >= 0 AND moisture <= 100)
);
CREATE INDEX IF NOT EXISTS ix_soil_tests_farmer_created ON soil_tests (farmer_id, created_at);
CREATE INDEX IF NOT EXISTS ix_soil_tests_farm           ON soil_tests (farm_id);

CREATE TABLE IF NOT EXISTS soil_images (
    id                   SERIAL PRIMARY KEY,
    farmer_id            INTEGER      NOT NULL REFERENCES farmers (id) ON DELETE CASCADE,
    soil_test_id         INTEGER      REFERENCES soil_tests (id) ON DELETE SET NULL,
    original_filename    VARCHAR(255) NOT NULL,        -- name supplied by the user (sanitised)
    stored_filename      VARCHAR(255) NOT NULL UNIQUE, -- random UUID name on disk
    processed_filename   VARCHAR(255) NOT NULL,        -- OpenCV output (PNG)
    segmented_filename   VARCHAR(255) NOT NULL,        -- GrabCut background removed (PNG)
    comparison_filename  VARCHAR(255) NOT NULL,        -- before/after image (JPEG)
    image_format         VARCHAR(10)  NOT NULL,        -- detected from file content: jpeg/png/webp
    file_size_bytes      INTEGER      NOT NULL,
    sha256               VARCHAR(64)  NOT NULL,        -- used to detect duplicate uploads
    width                INTEGER      NOT NULL,
    height               INTEGER      NOT NULL,
    processed_width      INTEGER      NOT NULL,
    processed_height     INTEGER      NOT NULL,
    preprocessing        JSONB        NOT NULL,        -- pipeline steps, parameters, validation checks
    quality              JSONB        NOT NULL,        -- brightness, contrast, sharpness, warnings
    color_features       JSONB        NOT NULL,        -- mean colour, LAB, HSV, dominant colours
    created_at           TIMESTAMPTZ  NOT NULL DEFAULT now(),
    CONSTRAINT uq_soil_images_farmer_sha256 UNIQUE (farmer_id, sha256),
    CONSTRAINT ck_soil_images_size CHECK (file_size_bytes > 0)
);
CREATE INDEX IF NOT EXISTS ix_soil_images_soil_test      ON soil_images (soil_test_id);
CREATE INDEX IF NOT EXISTS ix_soil_images_farmer_created ON soil_images (farmer_id, created_at);
