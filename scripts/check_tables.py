#!/usr/bin/env python3
"""Script to check database tables and their contents."""
import psycopg2
import pandas as pd
from pathlib import Path
import json

def get_db_connection():
    """Establish connection to the PostgreSQL database."""
    try:
        # Load database configuration
        config_dir = Path(__file__).parent.parent / "config"
        config_path = config_dir / "config.json"
        
        if not config_path.exists():
            example_path = config_dir / "config.example.json"
            print(f"⚠️ config.json not found, using example config at {example_path}")
            config_path = example_path
            
        with open(config_path) as f:
            config = json.load(f)
        
        db_config = config.get('database', {})
        
        conn = psycopg2.connect(
            host=db_config.get('host', 'localhost'),
            port=db_config.get('port', 5432),
            database=db_config.get('dbname', 'youtube_trending'),
            user=db_config.get('user', 'youtube_etl'),
            password=db_config.get('password', '')
        )
        return conn
    except Exception as e:
        print(f"❌ Error connecting to database: {e}")
        return None

def main():
    """Main function to check database tables and their contents."""
    conn = get_db_connection()
    if not conn:
        return
    
    try:
        cursor = conn.cursor()
        
        # List all tables
        print("\n=== Database Tables ===")
        cursor.execute("""
            SELECT table_name, 
                   pg_size_pretty(pg_total_relation_size(table_name)) as size,
                   (SELECT reltuples FROM pg_class WHERE oid = (quote_ident(table_schema) || '.' || quote_ident(table_name))::regclass) as estimated_rows
            FROM information_schema.tables 
            WHERE table_schema = 'public'
            ORDER BY table_name;
        """)
        
        tables = cursor.fetchall()
        if not tables:
            print("No tables found in the database.")
            return
            
        for table in tables:
            table_name, size, estimated_rows = table
            print(f"\n📊 Table: {table_name} (Size: {size}, Estimated Rows: {int(estimated_rows) if estimated_rows else 0})")
            
            # Get column information
            cursor.execute("""
                SELECT column_name, data_type 
                FROM information_schema.columns 
                WHERE table_name = %s
                ORDER BY ordinal_position;
            """, (table_name,))
            
            columns = cursor.fetchall()
            print("\nColumns:")
            for col_name, col_type in columns:
                print(f"  - {col_name}: {col_type}")
            
            # Get sample data
            try:
                cursor.execute(f'SELECT * FROM "{table_name}" LIMIT 3')
                sample = cursor.fetchall()
                if sample:
                    print("\nSample Rows:")
                    col_names = [desc[0] for desc in cursor.description]
                    print("  " + " | ".join(f"{name[:15]:<15}" for name in col_names))
                    print("  " + "-" * (len(col_names) * 16))
                    for row in sample:
                        print("  " + " | ".join(f"{str(val)[:15]:<15}" for val in row))
                else:
                    print("\nNo data in table.")
            except Exception as e:
                print(f"\n❌ Could not fetch sample data: {e}")
    
    except Exception as e:
        print(f"❌ Error: {e}")
    
    finally:
        if conn:
            conn.close()

if __name__ == "__main__":
    main()
