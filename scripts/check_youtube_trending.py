#!/usr/bin/env python3
"""Check data in the youtube_trending table."""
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

def check_youtube_trending():
    """Check data in the youtube_trending table."""
    print("🔍 Connecting to database...")
    conn = get_db_connection()
    if not conn:
        return
    
    try:
        # Get table info
        with conn.cursor() as cursor:
            # Get row count
            cursor.execute("SELECT COUNT(*) FROM youtube_trending;")
            count = cursor.fetchone()[0]
            print(f"\n📊 Table: youtube_trending")
            print(f"   Rows: {count}")
            
            if count > 0:
                # Get column names
                cursor.execute("SELECT column_name FROM information_schema.columns WHERE table_name = 'youtube_trending' ORDER BY ordinal_position;")
                columns = [row[0] for row in cursor.fetchall()]
                
                # Get sample data
                cursor.execute("SELECT * FROM youtube_trending LIMIT 5;")
                rows = cursor.fetchall()
                
                # Create DataFrame for better display
                import pandas as pd
                df = pd.DataFrame(rows, columns=columns)
                
                # Display selected columns for better readability
                display_columns = ['video_id', 'title', 'channel_title', 'view_count', 'like_count', 'published_at']
                if all(col in df.columns for col in display_columns):
                    print("\nSample data (first 5 rows):")
                    # Create a copy of the dataframe to avoid SettingWithCopyWarning
                    display_df = df[display_columns].copy()
                    # Truncate long text fields for better display
                    display_df['title'] = display_df['title'].str[:50] + '...'
                    display_df['channel_title'] = display_df['channel_title'].str[:20] + '...' if display_df['channel_title'].str.len().max() > 20 else display_df['channel_title']
                    print(display_df.head().to_string(index=False, justify='left'))
                else:
                    print("\nAvailable columns:", df.columns.tolist())
                    print("\nFirst 5 rows:")
                    print(df.head().to_string())
            
    except Exception as e:
        print(f"\n❌ Error: {e}")
    finally:
        conn.close()
        print("\n✅ Database connection closed.")

if __name__ == "__main__":
    check_youtube_trending()
