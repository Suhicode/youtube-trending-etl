#!/usr/bin/env python3
"""Check database contents with better formatting."""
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

def print_table(columns, rows):
    """Print a table with the given columns and rows."""
    # Calculate column widths
    col_widths = [max(len(str(col)), 10) for col in columns]
    for row in rows:
        for i, value in enumerate(row):
            col_widths[i] = max(col_widths[i], len(str(value)))
    
    # Print header
    header = " | ".join(str(col).ljust(width) for col, width in zip(columns, col_widths))
    print("\n" + "-" * len(header))
    print(header)
    print("-" * len(header))
    
    # Print rows
    for row in rows:
        print(" | ".join(str(val).ljust(width) for val, width in zip(row, col_widths)))
    
    print("-" * len(header) + "\n")

def main():
    """Main function to check database contents."""
    print("🔍 Connecting to database...")
    conn = get_db_connection()
    if not conn:
        return
    
    try:
        with conn.cursor() as cursor:
            # List all tables
            cursor.execute("""
                SELECT table_name 
                FROM information_schema.tables 
                WHERE table_schema = 'public'
                ORDER BY table_name;
            """)
            tables = [row[0] for row in cursor.fetchall()]
            
            if not tables:
                print("\n❌ No tables found in the database.")
                return
                
            print(f"\n📊 Found {len(tables)} tables: {', '.join(tables)}\n")
            
            for table in tables:
                # Get row count
                cursor.execute(f"SELECT COUNT(*) FROM {table};")
                count = cursor.fetchone()[0]
                print(f"\n📋 Table: {table} (Rows: {count})")
                
                if count > 0:
                    # Get column names
                    cursor.execute("""
                        SELECT column_name, data_type 
                        FROM information_schema.columns 
                        WHERE table_name = %s 
                        ORDER BY ordinal_position;
                    """, (table,))
                    
                    columns = [desc[0] for desc in cursor.description]
                    col_info = cursor.fetchall()
                    
                    # Print column info
                    print("\nColumns:")
                    print_table(["Name", "Type"], [(name, dtype) for name, dtype in col_info])
                    
                    # Get sample data
                    cursor.execute(f"SELECT * FROM {table} LIMIT 5;")
                    rows = cursor.fetchall()
                    
                    # Truncate long text fields for display
                    display_rows = []
                    for row in rows:
                        display_row = []
                        for i, val in enumerate(row):
                            if val and isinstance(val, str) and len(str(val)) > 50:
                                display_row.append(str(val)[:47] + "...")
                            else:
                                display_row.append(val)
                        display_rows.append(display_row)
                    
                    print("Sample data:")
                    print_table(columns, display_rows)
                    
    except Exception as e:
        print(f"\n❌ Error: {e}")
    finally:
        conn.close()
        print("\n✅ Database connection closed.")

if __name__ == "__main__":
    main()
