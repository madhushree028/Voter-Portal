import sqlite3

conn = sqlite3.connect("voters.db")
conn.row_factory = sqlite3.Row
cursor = conn.cursor()

def print_table(table_name):
    print(f"\n--- {table_name.upper()} TABLE ---")
    cursor.execute(f"SELECT * FROM {table_name}")
    rows = cursor.fetchall()
    for row in rows:
        print(dict(row))

for table in ["users", "candidates", "polling_booths", "votes", "election_config"]:
    try:
        print_table(table)
    except Exception as e:
        print(f"Error reading {table}: {e}")

conn.close()