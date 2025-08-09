#!/usr/bin/env python3
"""Script to verify database connection and check data in youtube_trending table."""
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

def check_table_data():
    """Check data in the youtube_trending table."""
    print("🔍 Connecting to database...")
    conn = get_db_connection()
    if not conn:
        return
    
    try:
        with conn.cursor() as cursor:
            # Check if table exists
            cursor.execute("""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables 
                    WHERE table_name = 'youtube_trending'
                );
            """)
            table_exists = cursor.fetchone()[0]
            
            if not table_exists:
                print("❌ Error: 'youtube_trending' table does not exist.")
                return
            
            # Get row count
            cursor.execute("SELECT COUNT(*) FROM youtube_trending;")
            count = cursor.fetchone()[0]
            print(f"\n📊 Table: youtube_trending")
            print(f"   Total Rows: {count}")
            
            if count > 0:
                # Get sample data
                cursor.execute("""
                    SELECT 
                        video_id, 
                        SUBSTRING(title, 1, 30) as title,
                        channel_title,
                        view_count,
                        published_at
                    FROM youtube_trending 
                    ORDER BY view_count DESC 
                    LIMIT 5;
                """)
                
                # Get column names
                columns = [desc[0] for desc in cursor.description]
                
                # Print header
                print("\nSample data (first 5 rows):")
                print("-" * 100)
                print(" | ".join(f"{col:<15}" for col in columns))
                print("-" * 100)
                
                # Print rows
                for row in cursor.fetchall():
                    # Format each field to a fixed width
                    formatted_row = []
                    for field in row:
                        if field is None:
                            formatted_row.append("NULL".ljust(15))
                        else:
                            formatted_row.append(str(field)[:15].ljust(15))
                    print(" | ".join(formatted_row))
            
    except Exception as e:
        print(f"\n❌ Error: {e}")
    finally:
        conn.close()
        print("\n✅ Database connection closed.")

if __name__ == "__main__":
    check_table_data()
