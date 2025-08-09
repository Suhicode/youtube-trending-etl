#!/usr/bin/env python3
"""List all tables in the database."""
import psycopg2
import json
from pathlib import Path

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

def list_tables():
    """List all tables in the database."""
    print("🔍 Connecting to database...")
    conn = get_db_connection()
    if not conn:
        return
    
    try:
        with conn.cursor() as cursor:
            # List all tables
            cursor.execute("""
                SELECT 
                    table_schema,
                    table_name, 
                    pg_size_pretty(pg_total_relation_size(quote_ident(table_schema) || '.' || quote_ident(table_name))) as size,
                    pg_stat_get_live_tuples((quote_ident(table_schema) || '.' || quote_ident(table_name))::regclass) as row_count
                FROM information_schema.tables
                WHERE table_schema NOT IN ('pg_catalog', 'information_schema')
                ORDER BY pg_total_relation_size(quote_ident(table_schema) || '.' || quote_ident(table_name)) DESC;
            """)
            
            print("\n📊 Database Tables:")
            print("-" * 100)
            print(f"{'Schema':<15} | {'Table':<30} | {'Size':<10} | {'Rows'}")
            print("-" * 100)
            
            for schema, table, size, rows in cursor.fetchall():
                print(f"{schema:<15} | {table:<30} | {size:<10} | {rows}")
            
    except Exception as e:
        print(f"\n❌ Error: {e}")
    finally:
        conn.close()
        print("\n✅ Database connection closed.")

if __name__ == "__main__":
    list_tables()
