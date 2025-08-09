#!/usr/bin/env python3
"""Script to check database tables and their row counts."""
import psycopg2
from pathlib import Path
import json

def get_db_connection():
    """Establish connection to the PostgreSQL database."""
    try:
        # Load database configuration
        config_dir = Path(__file__).parent.parent / "config"
        config_path = config_dir / "config.json"
        
        with open(config_path) as f:
            config = json.load(f)
        
        db_config = config.get('database', {})
        
        conn = psycopg2.connect(
            host=db_config.get('host', 'localhost'),
            port=db_config.get('port', 5432),
            database=db_config.get('name', 'youtube_trending'),
            user=db_config.get('user', 'postgres'),
            password=db_config.get('password', 'suhi5213')
        )
        return conn
    except Exception as e:
        print(f"❌ Error connecting to database: {e}")
        return None

def check_tables_data():
    """Check tables and their row counts."""
    print("🔍 Connecting to database...")
    conn = get_db_connection()
    if not conn:
        print("❌ Could not connect to database. Please check your configuration.")
        return
    
    try:
        cursor = conn.cursor()
        
        # Get list of all tables
        cursor.execute("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'public'
            ORDER BY table_name;
        """)
        
        tables = cursor.fetchall()
        
        if not tables:
            print("\n❌ No tables found in the database.")
            return
            
        print(f"\n📊 Found {len(tables)} tables in the database:")
        
        # Get row count for each table
        for table in tables:
            table_name = table[0]
            try:
                cursor.execute(f"SELECT COUNT(*) FROM {table_name};")
                count = cursor.fetchone()[0]
                print(f"\n📋 Table: {table_name}")
                print(f"   Rows: {count}")
                
                # Show first few rows if table has data
                if count > 0:
                    cursor.execute(f"SELECT * FROM {table_name} LIMIT 5;")
                    columns = [desc[0] for desc in cursor.description]
                    rows = cursor.fetchall()
                    
                    print("\n   First few rows:")
                    print("   " + " | ".join(columns))
                    print("   " + "-" * (sum(len(str(col)) for col in columns) + 3 * (len(columns) - 1)))
                    
                    for row in rows:
                        print("   " + " | ".join(str(value) for value in row))
            except Exception as e:
                print(f"\n⚠️ Error checking table {table_name}: {str(e)[:100]}...")
                continue
                
    except Exception as e:
        print(f"\n❌ Error: {e}")
    finally:
        cursor.close()
        conn.close()
        print("\n✅ Database connection closed.")

if __name__ == "__main__":
    check_tables_data()
