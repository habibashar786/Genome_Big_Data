#!/bin/bash
set -e

# GenomeFlow: Initialize multiple PostgreSQL databases on container start
# Used by docker-compose for PostgreSQL service

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<-EOSQL
    CREATE DATABASE genomeflow;
    GRANT ALL PRIVILEGES ON DATABASE genomeflow TO airflow;
EOSQL
