#!/usr/bin/env python3
"""Simple script to check database connection and list tables."""
import psycopg2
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
    """Main function to check database connection and list tables."""
    print("🔍 Checking database connection...")
    conn = get_db_connection()
    if not conn:
        print("❌ Could not connect to database. Please check your configuration.")
        return
    
    try:
        cursor = conn.cursor()
        
        # List all tables
        print("\n📋 Listing all tables in the database:")
        cursor.execute("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'public'
            ORDER BY table_name;
        """)
        
        tables = cursor.fetchall()
        if not tables:
            print("No tables found in the database.")
            return
            
        print("\nFound tables:")
        for table in tables:
            table_name = table[0]
            print(f"\n📊 Table: {table_name}")
            
            # Get column information
            cursor.execute("""
                SELECT column_name, data_type 
                FROM information_schema.columns 
                WHERE table_name = %s
                ORDER BY ordinal_position;
            """, (table_name,))
            
            columns = cursor.fetchall()
            print("  Columns:")
            for col_name, col_type in columns:
                print(f"    - {col_name}: {col_type}")
            
            # Get row count
            cursor.execute(f'SELECT COUNT(*) FROM "{table_name}"')
            count = cursor.fetchone()[0]
            print(f"  Row count: {count}")
            
            # Get sample data if table is not empty
            if count > 0:
                cursor.execute(f'SELECT * FROM "{table_name}" LIMIT 1')
                sample = cursor.fetchone()
                if sample:
                    print("  First row sample:")
                    col_names = [desc[0] for desc in cursor.description]
                    for name, value in zip(col_names, sample):
                        print(f"    {name}: {value}")
    
    except Exception as e:
        print(f"❌ Error: {e}")
    
    finally:
        if conn:
            conn.close()
            print("\n✅ Database connection closed.")

if __name__ == "__main__":
    main()
