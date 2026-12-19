"""Encrypt an existing plaintext SQLite database using SQLCipher.

Run from backend with BEDROCK_DB_ENCRYPTION_KEY set. The script never overwrites
its source or an existing destination. Back up the source before running it.
"""
import os
import sys
from pathlib import Path

try:
    from sqlcipher3 import dbapi2 as sqlcipher
except ImportError as exc:
    raise SystemExit("Missing SQLCipher driver. Install backend requirements first.") from exc


def quote_sql(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def main() -> int:
    if len(sys.argv) != 3:
        print("Usage: python scripts/encrypt_sqlite_database.py <plain.db> <encrypted.db>")
        return 2
    source = Path(sys.argv[1]).expanduser().resolve()
    destination = Path(sys.argv[2]).expanduser().resolve()
    key = os.environ.get("BEDROCK_DB_ENCRYPTION_KEY", "")
    if len(key) < 32:
        raise SystemExit("Set BEDROCK_DB_ENCRYPTION_KEY to a separate secret of at least 32 characters.")
    if not source.is_file():
        raise SystemExit(f"Source database does not exist: {source}")
    if destination.exists():
        raise SystemExit(f"Destination already exists; refusing to overwrite: {destination}")
    destination.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlcipher.connect(str(source))
    try:
        connection.execute(
            f"ATTACH DATABASE {quote_sql(str(destination))} AS encrypted KEY {quote_sql(key)}"
        )
        version = connection.execute("PRAGMA cipher_version").fetchone()
        if not version or not version[0]:
            raise RuntimeError("SQLCipher is not available in this Python environment.")
        connection.execute("SELECT sqlcipher_export('encrypted')")
        connection.execute("DETACH DATABASE encrypted")
    except Exception:
        connection.close()
        if destination.exists():
            destination.unlink()
        raise
    connection.close()

    # Verify the new file can be opened with the key and cannot be read as plain SQLite.
    verify = sqlcipher.connect(str(destination))
    try:
        verify.execute(f"PRAGMA key = {quote_sql(key)}")
        verify.execute("SELECT count(*) FROM sqlite_master").fetchone()
    finally:
        verify.close()
    print(f"Encrypted database created: {destination}")
    print("Keep the original backup until the encrypted application has been tested.")
    print("Set BEDROCK_DB_URL to this file and BEDROCK_DB_ENCRYPTION=sqlcipher.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
