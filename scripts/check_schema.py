#!/usr/bin/env python3
"""Script to check database schema and sample data."""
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
    """Main function to check database schema and sample data."""
    conn = get_db_connection()
    if not conn:
        return
    
    try:
        cursor = conn.cursor()
        
        # List all tables
        print("\n=== Database Tables ===")
        cursor.execute("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'public'
            ORDER BY table_name;
        """)
        tables = [row[0] for row in cursor.fetchall()]
        print(f"Found tables: {', '.join(tables) or 'None'}")
        
        # For each table, show columns and sample data
        for table in tables:
            print(f"\n=== Table: {table} ===")
            
            # Get column information
            cursor.execute("""
                SELECT column_name, data_type 
                FROM information_schema.columns 
                WHERE table_name = %s
                ORDER BY ordinal_position;
            """, (table,))
            
            columns = cursor.fetchall()
            print("\nColumns:")
            for col_name, col_type in columns:
                print(f"  - {col_name}: {col_type}")
            
            # Get row count
            cursor.execute(f'SELECT COUNT(*) FROM "{table}"')
            count = cursor.fetchone()[0]
            print(f"\nRow count: {count}")
            
            # Show sample data
            if count > 0:
                print("\nSample data (first 3 rows):")
                cursor.execute(f'SELECT * FROM "{table}" LIMIT 3')
                sample = cursor.fetchall()
                col_names = [desc[0] for desc in cursor.description]
                
                # Print header
                print("  " + " | ".join(f"{name:<15}" for name in col_names))
                print("  " + "-" * (len(col_names) * 18))
                
                # Print rows
                for row in sample:
                    print("  " + " | ".join(f"{str(val)[:15]:<15}" for val in row))
    
    except Exception as e:
        print(f"❌ Error: {e}")
    
    finally:
        if conn:
            conn.close()

if __name__ == "__main__":
    main()
