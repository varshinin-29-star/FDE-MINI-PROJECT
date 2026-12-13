
import sqlite3

# Connect to database
conn = sqlite3.connect("transport.db")
cursor = conn.cursor()

# Display all tables
cursor.execute("""
SELECT name FROM sqlite_master
WHERE type='table';
""")

tables = cursor.fetchall()

print("DATABASE TABLES:")

for table in tables:
    print("\nTable:", table[0])

    cursor.execute(f"PRAGMA table_info('{table[0]}')")
    columns = cursor.fetchall()

    print("Columns:")
    for col in columns:
        print(col[1], "-", col[2])

conn.close()
