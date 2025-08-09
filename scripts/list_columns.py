#!/usr/bin/env python3
"""Script to list column names from youtube_trending table."""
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

def main():
    """Main function to list column names."""
    print("🔍 Connecting to database...")
    conn = get_db_connection()
    if not conn:
        return
    
    try:
        with conn.cursor() as cursor:
            # Get column names
            cursor.execute("""
                SELECT column_name, data_type
                FROM information_schema.columns 
                WHERE table_name = 'youtube_trending'
                ORDER BY ordinal_position;
            """)
            
            print("\n📋 Columns in youtube_trending table:")
            print("-" * 80)
            print(f"{'Column Name':<30} | {'Data Type':<20} | Description")
            print("-" * 80)
            
            for col_name, data_type in cursor.fetchall():
                print(f"{col_name:<30} | {data_type:<20} | ")
            
    except Exception as e:
        print(f"\n❌ Error: {e}")
    finally:
        conn.close()
        print("\n✅ Database connection closed.")

if __name__ == "__main__":
    main()
