-- Queries to run in pgAdmin (Query Tool) or psql for the Database screenshots.
-- Connect to the soil_analytics database first:  psql -U soil_user -d soil_analytics

-- 1. Table list.
-- In psql use the meta-command:
--   \dt
-- In pgAdmin's Query Tool, "\dt" does not work. Use this instead:
SELECT table_name, table_type
FROM information_schema.tables
WHERE table_schema = 'public'
ORDER BY table_name;

-- 2. Farmers (password hashes deliberately excluded)
SELECT id, full_name, email, phone, location, created_at FROM farmers ORDER BY id;

-- 2b. Farms
SELECT id, farmer_id, name, village, district, area_acres, soil_type, irrigation_source, created_at
FROM farms ORDER BY id;

-- 3. Soil test records
SELECT t.id, t.farmer_id, f.name AS farm, t.sample_label, t.sample_date,
       t.nitrogen, t.phosphorus, t.potassium, t.ph, t.organic_matter, t.moisture
FROM soil_tests t LEFT JOIN farms f ON f.id = t.farm_id
ORDER BY t.id;

-- 4. Soil image records
SELECT id, farmer_id, soil_test_id, original_filename, image_format, file_size_bytes,
       width, height, processed_width, processed_height, created_at
FROM soil_images ORDER BY id;

-- 5. Relationship: images joined to their soil test and farmer
SELECT i.id AS image_id, i.original_filename, t.id AS soil_test_id, t.sample_label, f.full_name
FROM soil_images i
JOIN farmers f ON f.id = i.farmer_id
LEFT JOIN soil_tests t ON t.id = i.soil_test_id
ORDER BY i.id;

-- 5b. Per-farm soil summary
SELECT f.id, f.name, count(t.id) AS soil_tests,
       round(avg(t.nitrogen), 1) AS avg_n, round(avg(t.ph), 2) AS avg_ph,
       max(t.sample_date) AS last_sampled
FROM farms f LEFT JOIN soil_tests t ON t.farm_id = f.id
GROUP BY f.id, f.name ORDER BY f.id;

-- 6. OpenCV results stored as JSONB
SELECT id,
       preprocessing->>'orientation_applied' AS orientation_fix,
       preprocessing->'segmentation'->>'foreground_ratio' AS foreground,
       quality->>'brightness_mean_0_255'   AS brightness,
       quality->>'sharpness_laplacian_var' AS sharpness,
       quality->'warnings'                 AS warnings,
       color_features->>'mean_hex'         AS mean_colour,
       jsonb_array_length(preprocessing->'steps') AS pipeline_steps
FROM soil_images ORDER BY id;

-- 7. Constraints (shows foreign keys and CHECK rules)
SELECT conrelid::regclass AS table_name, conname, pg_get_constraintdef(oid) AS definition
FROM pg_constraint
WHERE conrelid::regclass::text IN ('farmers', 'farms', 'soil_tests', 'soil_images')
ORDER BY 1, 2;
