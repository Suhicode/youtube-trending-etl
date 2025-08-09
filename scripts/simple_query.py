#!/usr/bin/env python3
"""Simple script to query the youtube_trending table."""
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
    """Run a simple query to check the data."""
    print("🔍 Connecting to database...")
    conn = get_db_connection()
    if not conn:
        return
    
    try:
        with conn.cursor() as cursor:
            # Simple query to get video count
            cursor.execute("SELECT COUNT(*) FROM youtube_trending;")
            count = cursor.fetchone()[0]
            print(f"\n📊 Total videos in youtube_trending table: {count}")
            
            if count > 0:
                # Get a sample of the data
                print("\nSample data from youtube_trending table:")
                print("-" * 100)
                
                # Simple query to get basic video info
                cursor.execute("""
                    SELECT 
                        video_id, 
                        LEFT(title, 30) || '...' as short_title,
                        channel_title,
                        view_count,
                        published_at
                    FROM youtube_trending 
                    ORDER BY view_count DESC 
                    LIMIT 5;
                """)
                
                # Print column headers
                columns = [desc[0] for desc in cursor.description]
                print(" | ".join(f"{col:<15}" for col in columns))
                print("-" * 100)
                
                # Print rows
                for row in cursor.fetchall():
                    print(" | ".join(str(field)[:15].ljust(15) for field in row))
                
    except Exception as e:
        print(f"\n❌ Error: {e}")
    finally:
        conn.close()
        print("\n✅ Database connection closed.")

if __name__ == "__main__":
    main()
