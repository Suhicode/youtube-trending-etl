#!/usr/bin/env python3
"""
Script to check the database structure and list all tables with their columns.
"""
import psycopg2
import json
from pathlib import Path

def get_db_connection():
    """Establish connection to the PostgreSQL database."""
    try:
        # Load database configuration
        config_path = Path(__file__).parent.parent / "config" / "config.json"
        with open(config_path) as f:
            config = json.load(f)
        
        db_config = config.get('database', {})
        
        conn = psycopg2.connect(
            host=db_config.get('host', 'localhost'),
            port=db_config.get('port', 5432),
            database=db_config.get('name', 'youtube_trending'),
            user=db_config.get('user', 'postgres'),
            password=db_config.get('password', '')
        )
        return conn
    except Exception as e:
        print(f"❌ Error connecting to database: {e}")
        return None

def list_tables_and_columns():
    """List all tables and their columns in the database."""
    conn = get_db_connection()
    if not conn:
        return
    
    try:
        cursor = conn.cursor()
        
        # Get all tables in the public schema
        cursor.execute("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'public'
            ORDER BY table_name;
        """)
        
        tables = cursor.fetchall()
        
        if not tables:
            print("❌ No tables found in the database.")
            return
        
        print("\n📊 Database Tables and Columns:")
        print("=" * 50)
        
        for table in tables:
            table_name = table[0]
            print(f"\nTable: {table_name}")
            print("-" * (len(table_name) + 8))
            
            # Get columns for this table
            cursor.execute("""
                SELECT column_name, data_type 
                FROM information_schema.columns 
                WHERE table_schema = 'public' 
                AND table_name = %s
                ORDER BY ordinal_position;
            """, (table_name,))
            
            columns = cursor.fetchall()
            
            if not columns:
                print("  No columns found")
                continue
                
            for col in columns:
                print(f"  - {col[0]} ({col[1]})")
        
        print("\n" + "=" * 50)
        
    except Exception as e:
        print(f"❌ Error listing tables: {e}")
    finally:
        if conn:
            conn.close()

if __name__ == "__main__":
    print("🔍 Checking database structure...")
    list_tables_and_columns()
