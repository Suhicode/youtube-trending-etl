#!/usr/bin/env python3
"""Script to analyze column names and data types in the youtube_trending table."""
import psycopg2
from pathlib import Path
import json

def get_db_connection():
    """Establish connection to the PostgreSQL database."""
    try:
        config_dir = Path(__file__).parent.parent / "config"
        config_path = config_dir / "config.json"
        
        with open(config_path) as f:
            config = json.load(f)
        
        db_config = config.get('database', {})
        
        return psycopg2.connect(
            host=db_config.get('host', 'localhost'),
            port=db_config.get('port', 5432),
            database=db_config.get('name', 'youtube_trending'),
            user=db_config.get('user', 'postgres'),
            password=db_config.get('password', 'suhi5213')
        )
    except Exception as e:
        print(f"❌ Error connecting to database: {e}")
        return None

def analyze_table_columns():
    """Analyze columns in the youtube_trending table."""
    print("🔍 Connecting to database...")
    conn = get_db_connection()
    if not conn:
        return
    
    try:
        with conn.cursor() as cursor:
            # Get column information
            cursor.execute("""
                SELECT 
                    column_name, 
                    data_type,
                    is_nullable,
                    column_default
                FROM information_schema.columns 
                WHERE table_name = 'youtube_trending'
                ORDER BY ordinal_position;
            """)
            
            columns = cursor.fetchall()
            
            if not columns:
                print("❌ No columns found in youtube_trending table.")
                return
            
            print("\n📋 Columns in youtube_trending table:")
            print("-" * 90)
            print(f"{'Column Name':<25} | {'Data Type':<20} | {'Nullable':<8} | {'Default'}")
            print("-" * 90)
            
            for col in columns:
                col_name, data_type, is_nullable, default_val = col
                print(f"{col_name:<25} | {data_type:<20} | {is_nullable:<8} | {default_val or ''}")
            
            # Get a sample row to understand the data
            cursor.execute("""
                SELECT * 
                FROM youtube_trending 
                LIMIT 1;
            """)
            
            sample_row = cursor.fetchone()
            if sample_row:
                print("\n📝 Sample data from first row:")
                print("-" * 50)
                for i, col in enumerate(columns):
                    col_name = col[0]
                    value = sample_row[i]
                    print(f"{col_name}: {value}")
            
    except Exception as e:
        print(f"\n❌ Error: {e}")
    finally:
        conn.close()
        print("\n✅ Database connection closed.")

if __name__ == "__main__":
    analyze_table_columns()
