import sqlite3
import os

def initialize_querify_db():
    db_name = "qa_app.db"
    schema_file = "schema.sql"

    if not os.path.exists(schema_file):
        print(f"❌ Error: {schema_file} not found in the current directory.")
        return

    try:
        # Connect to SQLite
        conn = sqlite3.connect(db_name)
        cursor = conn.cursor()

        # CRITICAL: Enable Foreign Key support in SQLite
        conn.execute("PRAGMA foreign_keys = ON;")

        # Read and execute the schema
        with open(schema_file, 'r', encoding='utf-8') as f:
            schema_sql = f.read()
        
        # executescript runs multiple statements separated by ;
        cursor.executescript(schema_sql)
        conn.commit()

        print(f"✅ Success! '{db_name}' has been initialized.")

        # Verification: List all tables created
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = cursor.fetchall()
        print("--- Tables Created ---")
        for table in tables:
            if not table[0].startswith('sqlite_'):
                print(f" - {table[0]}")

    except sqlite3.Error as e:
        print(f"❌ SQLite Error: {e}")
    except Exception as e:
        print(f"❌ General Error: {e}")
    finally:
        if conn:
            conn.close()

if __name__ == "__main__":
    initialize_querify_db()