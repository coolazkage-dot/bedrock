# BEDROCK database encryption

## Local SQLite encryption (SQLCipher)

BEDROCK uses SQLCipher to encrypt the complete SQLite database file. Encryption is explicitly enabled so an existing plaintext database is never mistaken for an encrypted one.

### 1. Install dependencies

From PowerShell in the project root:

```powershell
.\.venv\Scripts\python.exe -m pip install -r .\backend\requirements.txt
```

### 2. Back up and convert an existing database

Stop the backend first. Make a copy of your existing database and keep it somewhere outside the project folder. From the `backend` directory, set a strong key in the current PowerShell session (use a password manager to generate/store a unique random secret of at least 32 characters):

```powershell
$env:BEDROCK_DB_ENCRYPTION_KEY = "PASTE_A_UNIQUE_RANDOM_SECRET_OF_AT_LEAST_32_CHARACTERS_HERE"
..\.venv\Scripts\python.exe .\scripts\encrypt_sqlite_database.py .\bedrock.db .\bedrock-encrypted.db
```

If your database is not `backend\bedrock.db`, replace the source path with its actual path. The script refuses to overwrite an existing destination. Keep the original backup until you have verified the encrypted copy and your application.

### 3. Configure the application

In the backend terminal, set:

```powershell
$env:BEDROCK_DB_URL = "sqlite:///./bedrock-encrypted.db"
$env:BEDROCK_DB_ENCRYPTION = "sqlcipher"
$env:BEDROCK_DB_ENCRYPTION_KEY = "THE_SAME_SECRET_USED_DURING_CONVERSION"
$env:BEDROCK_JWT_SECRET = "A_DIFFERENT_STABLE_RANDOM_SECRET_OF_AT_LEAST_32_CHARACTERS"
```

Then start the backend from `backend`:

```powershell
..\.venv\Scripts\python.exe -m uvicorn app:app --reload
```

The encrypted database is unreadable without its key. If the key or SQLCipher driver is missing, startup stops instead of opening a plaintext database.

## New local database

For a fresh database, set the same four environment variables above, but use a new database path. SQLCipher creates the database encrypted on first startup; no conversion script is needed.

## Hosted PostgreSQL

SQLCipher only applies to SQLite. For PostgreSQL, use the hosting provider's managed encryption-at-rest feature, encrypted backups, TLS, private networking, and a restricted database user. Keep the PostgreSQL connection string in a server-side secret, never in frontend files.

## Key handling and backups

- Never commit the database key, JWT secret, `.env`, or database file.
- Never reuse the JWT secret as the database encryption key.
- Store the key separately from the database and backups.
- Restrict access to backups and periodically test restoring one.
- Changing the key requires a deliberate SQLCipher rekey/migration procedure; do not simply replace the environment variable.
- Encryption at rest does not replace authorization, validation, access logging, secure transport, or application-level protections.
