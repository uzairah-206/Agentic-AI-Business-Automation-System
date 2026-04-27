-- infra/docker/postgres/init.sql
-- Runs once when the PostgreSQL container is first created.

-- Enable useful extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";   -- trigram text search
CREATE EXTENSION IF NOT EXISTS "btree_gin"; -- combined index support

-- Ensure the application user exists and has the right privileges
-- (The POSTGRES_USER env var already creates the user; this is a guard)
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = current_user) THEN
        CREATE ROLE agentic_user WITH LOGIN PASSWORD 'changeme';
    END IF;
END
$$;

GRANT ALL PRIVILEGES ON DATABASE agentic_db TO agentic_user;
