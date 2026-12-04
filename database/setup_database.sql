-- Run ONCE as the PostgreSQL superuser (usually "postgres") to create the
-- application user and databases. Replace CHANGE_ME with your own password
-- and put the same password in .env (DATABASE_URL and TEST_DATABASE_URL).
--
--   psql -U postgres -f database/setup_database.sql
--
-- (Alternatively do the same in pgAdmin: Login/Group Roles -> Create, then Databases -> Create.)

CREATE ROLE soil_user WITH LOGIN PASSWORD 'CHANGE_ME';
CREATE DATABASE soil_analytics      OWNER soil_user ENCODING 'UTF8';
CREATE DATABASE soil_analytics_test OWNER soil_user ENCODING 'UTF8';
