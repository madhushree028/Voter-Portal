import sqlite3
import os

db_path = "voters.db"

def run_migration():
    print("Starting database migration...")
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    # 1. Ensure users table exists and has necessary columns
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            email TEXT UNIQUE,
            password TEXT,
            age INTEGER,
            ward TEXT,
            role TEXT
        )
    ''')
    
    # Check for photo_path column
    cursor.execute("PRAGMA table_info(users)")
    columns = [row["name"] for row in cursor.fetchall()]
    
    if "photo_path" not in columns:
        print("Adding photo_path column to users table...")
        cursor.execute("ALTER TABLE users ADD COLUMN photo_path TEXT DEFAULT 'images/voter-photo.jpg'")
        conn.commit()

    # 2. Create candidates table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS candidates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE,
            party TEXT,
            symbol TEXT
        )
    ''')
    conn.commit()

    # Seed candidates if empty
    cursor.execute("SELECT COUNT(*) as count FROM candidates")
    if cursor.fetchone()["count"] == 0:
        print("Seeding initial candidates...")
        initial_candidates = [
            ("Asha K", "People Welfare Party", "images/symbol_peoples_welfare.png"),
            ("Ramesh P", "Development Party", "images/symbol_development.png"),
            ("Suresh Kumar", "Independent", "images/symbol_independent.png")
        ]
        cursor.executemany(
            "INSERT INTO candidates (name, party, symbol) VALUES (?, ?, ?)",
            initial_candidates
        )
        conn.commit()

    # 3. Create election_config table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS election_config (
            key TEXT PRIMARY KEY,
            value TEXT
        )
    ''')
    conn.commit()

    # Seed configuration if empty
    cursor.execute("SELECT COUNT(*) as count FROM election_config")
    if cursor.fetchone()["count"] == 0:
        print("Seeding election settings...")
        cursor.executemany(
            "INSERT INTO election_config (key, value) VALUES (?, ?)",
            [
                ("voting_date", "2026-07-15"),
                ("election_title", "General Assembly Elections 2026")
            ]
        )
        conn.commit()

    print("Database migration completed successfully!")
    conn.close()

if __name__ == "__main__":
    run_migration()
