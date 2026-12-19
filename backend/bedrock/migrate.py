"""Small additive migrations for databases created by older builds.

The prototype does not use Alembic. `create_all` makes new tables, but it does not
add new columns to tables that already exist. This module adds only new nullable
or defaulted columns; it never drops or changes existing data. Run automatically
at start-up (see database.py). Back up your database before upgrading.
"""
from sqlalchemy import inspect, text

# (table, column, SQL type + default)
ADDITIVE_COLUMNS = [
    ("listings", "status", "VARCHAR(32) DEFAULT 'unverified'"),
    ("listings", "category", "VARCHAR(24) DEFAULT 'residential'"),
    ("listings", "province", "VARCHAR(60) DEFAULT ''"),
    ("listings", "neighbourhood", "VARCHAR(80) DEFAULT ''"),
    ("listings", "currency", "VARCHAR(4) DEFAULT 'USD'"),
    ("listings", "verified_scope", "TEXT DEFAULT ''"),
    ("listings", "verified_at", "DATETIME"),
    ("listings", "verified_by", "VARCHAR(120) DEFAULT ''"),
    ("products", "min_order_qty", "FLOAT"),
    ("supply_quotation_responses", "completed_at", "DATETIME"),
]


def apply_additive_migrations(engine):
    """Add missing columns to existing tables. Safe to run on every start-up."""
    inspector = inspect(engine)
    existing_tables = set(inspector.get_table_names())
    added = []
    for table, column, ddl in ADDITIVE_COLUMNS:
        if table not in existing_tables:
            continue  # create_all will (or did) make the table with the column already
        columns = {c["name"] for c in inspector.get_columns(table)}
        if column in columns:
            continue
        dialect_ddl = ddl.replace("DATETIME", "TIMESTAMP") if engine.dialect.name != "sqlite" else ddl
        with engine.begin() as connection:
            connection.execute(text(f"ALTER TABLE {table} ADD COLUMN {column} {dialect_ddl}"))
        added.append(f"{table}.{column}")
    return added
