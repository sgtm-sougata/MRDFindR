import os
import re
import sqlite3
import uuid
import datetime
import bcrypt
from getpass import getpass


def resolve_db_path() -> str:
    """Resolve sqlite path from DATABASE_URL or use default."""
    db_url = os.getenv("DATABASE_URL") or "sqlite+aiosqlite:///database/medfindr_chat.db"
    if db_url.startswith("sqlite+aiosqlite:///"):
        return db_url.replace("sqlite+aiosqlite:///", "", 1)
    if db_url.startswith("sqlite:///"):
        return db_url.replace("sqlite:///", "", 1)
    return "database/medfindr_chat.db"


def validate_password(pw: str) -> tuple[bool, str]:
    """Basic password policy: >=8 chars, upper, lower, digit, special."""
    if len(pw) < 8:
        return False, "Password must be at least 8 characters long."
    if not re.search(r"[A-Z]", pw):
        return False, "Password must include at least one uppercase letter."
    if not re.search(r"[a-z]", pw):
        return False, "Password must include at least one lowercase letter."
    if not re.search(r"\d", pw):
        return False, "Password must include at least one digit."
    if not re.search(r"[^A-Za-z0-9]", pw):
        return False, "Password must include at least one special character."
    return True, ""


def main():
    print("User reset and create tool (will delete all existing users).\n")
    username = input("Enter username: ").strip()
    if not username:
        print("Username cannot be empty.")
        return

    while True:
        pw = getpass("Enter password: ")
        pw2 = getpass("Confirm password: ")
        if pw != pw2:
            print("Passwords do not match. Try again.\n")
            continue
        ok, msg = validate_password(pw)
        if not ok:
            print(f"Invalid password: {msg}\n")
            continue
        break

    db_path = resolve_db_path()
    db_dir = os.path.dirname(db_path) or "."
    os.makedirs(db_dir, exist_ok=True)

    print(f"\nUsing database: {db_path}")
    try:
        con = sqlite3.connect(db_path)
        cur = con.cursor()

        # Ensure required columns exist (best-effort)
        # Create users table if not exists with superset of needed columns
        cur.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,
                identifier TEXT UNIQUE,
                createdAt TEXT,
                metadata TEXT,
                password_hash TEXT
            );
            """
        )

        # Delete all users
        cur.execute("DELETE FROM users")

        # Insert the new user
        pw_hash = bcrypt.hashpw(pw.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
        now = datetime.datetime.utcnow().isoformat()
        cur.execute(
            "INSERT INTO users (id, identifier, createdAt, metadata, password_hash) VALUES (?, ?, ?, ?, ?)",
            (str(uuid.uuid4()), username, now, "{}", pw_hash),
        )
        con.commit()
        print("\nSuccess: All users deleted and the new user has been created.")
    except Exception as e:
        print(f"Error: {e}")
    finally:
        try:
            con.close()
        except Exception:
            pass


if __name__ == "__main__":
    main()
