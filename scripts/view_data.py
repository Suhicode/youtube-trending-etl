#!/usr/bin/env python3
"""View data from the youtube_trending table."""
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

def print_table(rows, columns, max_width=50):
    """Print a table with the given rows and columns."""
    # Calculate column widths
    col_widths = []
    for i, col in enumerate(columns):
        max_len = len(str(col))
        for row in rows:
            cell = str(row[i])
            if len(cell) > max_width:
                cell = cell[:max_width-3] + "..."
            max_len = max(max_len, len(cell))
        col_widths.append(min(max_len, max_width))
    
    # Print header
    header = []
    for col, width in zip(columns, col_widths):
        header.append(str(col).ljust(width)[:width])
    print(" | ".join(header))
    print("-" * (sum(col_widths) + 3 * (len(col_widths) - 1)))
    
    # Print rows
    for row in rows:
        row_str = []
        for i, cell in enumerate(row):
            cell_str = str(cell)
            if len(cell_str) > max_width:
                cell_str = cell_str[:max_width-3] + "..."
            row_str.append(cell_str.ljust(col_widths[i])[:col_widths[i]])
        print(" | ".join(row_str))

def main():
    """Main function to view data from the youtube_trending table."""
    print("🔍 Connecting to database...")
    conn = get_db_connection()
    if not conn:
        return
    
    try:
        with conn.cursor() as cursor:
            # Get row count
            cursor.execute("SELECT COUNT(*) FROM youtube_trending;")
            count = cursor.fetchone()[0]
            print(f"\n📊 Table: youtube_trending")
            print(f"   Total Rows: {count}")
            
            if count > 0:
                # Get column names
                cursor.execute("""
                    SELECT column_name 
                    FROM information_schema.columns 
                    WHERE table_name = 'youtube_trending' 
                    ORDER BY ordinal_position;
                """)
                columns = [row[0] for row in cursor.fetchall()]
                
                # Select a few important columns to display
                display_columns = [
                    'video_id', 'title', 'channel_title', 
                    'view_count', 'like_count', 'published_at'
                ]
                
                # Get sample data
                cursor.execute("""
                    SELECT video_id, title, channel_title, 
                           view_count, like_count, published_at
                    FROM youtube_trending 
                    ORDER BY view_count DESC 
                    LIMIT 5;
                """)
                
                rows = cursor.fetchall()
                
                print(f"\nTop 5 videos by view count:")
                print_table(rows, display_columns)
                
    except Exception as e:
        print(f"\n❌ Error: {e}")
    finally:
        conn.close()
        print("\n✅ Database connection closed.")

if __name__ == "__main__":
    main()
