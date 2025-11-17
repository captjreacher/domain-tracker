#!/bin/bash

# This script sets up the database by applying the schema and seeding it with an initial user.
# It requires the following environment variables to be set:
# - DATABASE_URL: The connection string for the PostgreSQL database.
# - SUPABASE_URL: The URL for the Supabase project.
# - SUPABASE_ANON_KEY: The anonymous key for the Supabase project.

# Exit immediately if a command exits with a non-zero status.
set -e

# Apply the database schema
echo "Applying database schema..."
psql "$DATABASE_URL" -f infra/schema.sql
echo "Schema applied successfully."

# Seed the database with the initial user
echo "Seeding the database with an initial user..."
python scripts/seed.py
echo "Database seeding complete."
