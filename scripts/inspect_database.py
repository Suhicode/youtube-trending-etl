#!/usr/bin/env python3
"""
Inspect database schema and data for YouTube Trending ETL.
"""
import psycopg2
from psycopg2 import sql
import pandas as pd
from tabulate import tabulate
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

def get_table_info(conn):
    """Get information about all tables in the database."""
    query = """
    SELECT 
        table_name,
        pg_size_pretty(pg_total_relation_size(quote_ident(table_name))) as size,
        pg_stat_get_live_tuples(quote_ident(table_name)::regclass) as row_count
    FROM information_schema.tables
    WHERE table_schema = 'public'
    ORDER BY pg_total_relation_size(quote_ident(table_name)) DESC;
    """
    
    with conn.cursor() as cursor:
        cursor.execute(query)
        columns = [desc[0] for desc in cursor.description]
        return pd.DataFrame(cursor.fetchall(), columns=columns)

def get_table_columns(conn, table_name):
    """Get column information for a specific table."""
    query = """
    SELECT 
        column_name, 
        data_type,
        is_nullable,
        column_default
    FROM information_schema.columns
    WHERE table_name = %s
    ORDER BY ordinal_position;
    """
    
    with conn.cursor() as cursor:
        cursor.execute(query, (table_name,))
        return cursor.fetchall()

def get_sample_data(conn, table_name, limit=5):
    """Get sample data from a table."""
    query = f"SELECT * FROM {table_name} LIMIT {limit};"
    
    try:
        with conn.cursor() as cursor:
            cursor.execute(query)
            if cursor.description:
                columns = [desc[0] for desc in cursor.description]
                data = cursor.fetchall()
                return pd.DataFrame(data, columns=columns)
            return pd.DataFrame()
    except Exception as e:
        print(f"⚠️ Error fetching data from {table_name}: {e}")
        return pd.DataFrame()

def main():
    """Main function to inspect the database."""
    print("🔍 Connecting to database...")
    conn = get_db_connection()
    if not conn:
        return
    
    try:
        # Get list of tables with size and row count
        print("\n📊 Database Tables:")
        tables_df = get_table_info(conn)
        if tables_df.empty:
            print("No tables found in the database.")
            return
            
        print(tabulate(tables_df, headers='keys', tablefmt='psql', showindex=False))
        
        # For each table, show columns and sample data
        for table in tables_df['table_name']:
            print(f"\n{'='*80}")
            print(f"📋 Table: {table}")
            print(f"{'='*80}")
            
            # Show columns
            columns = get_table_columns(conn, table)
            if columns:
                print("\nColumns:")
                col_df = pd.DataFrame(columns, columns=['name', 'type', 'nullable', 'default'])
                print(tabulate(col_df, headers='keys', tablefmt='psql', showindex=False))
            
            # Show sample data
            sample_data = get_sample_data(conn, table)
            if not sample_data.empty:
                print(f"\nSample data (first {len(sample_data)} rows):")
                print(tabulate(sample_data, headers='keys', tablefmt='psql', showindex=False))
            else:
                print("\nNo data in table.")
                
    except Exception as e:
        print(f"\n❌ Error: {e}")
    finally:
        conn.close()
        print("\n✅ Database connection closed.")

if __name__ == "__main__":
    main()
