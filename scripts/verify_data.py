#!/usr/bin/env python3
"""
Script to verify data in the YouTube trending videos database.
"""

import os
import sys
import json
import pandas as pd
from sqlalchemy import create_engine, text
from typing import Dict, Any

# Add the project root to the Python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

def load_config(config_path: str = None) -> Dict[str, Any]:
    """Load configuration from file or environment variables."""
    if config_path is None:
        config_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            'config',
            'config.json'
        )
    
    try:
        with open(config_path) as f:
            return json.load(f)
    except Exception as e:
        print(f"Error loading config: {e}")
        return {}

def get_db_connection(config: Dict[str, Any]):
    """Create a database connection using SQLAlchemy."""
    db_config = config.get('database', {})
    db_url = f"postgresql://{db_config['user']}:{db_config['password']}@{db_config['host']}:{db_config['port']}/{db_config['name']}"
    return create_engine(db_url)

def get_table_info(engine, table_name: str = 'youtube_trending'):
    """Get information about the table structure and row count."""
    with engine.connect() as conn:
        # Get row count
        count_result = conn.execute(text(f"SELECT COUNT(*) FROM {table_name}")).fetchone()
        row_count = count_result[0] if count_result else 0
        
        # Get column information
        columns_result = conn.execute(
            text("""
                SELECT column_name, data_type 
                FROM information_schema.columns 
                WHERE table_name = :table_name
                ORDER BY ordinal_position
            """),
            {'table_name': table_name}
        )
        columns = [f"{row[0]} ({row[1]})" for row in columns_result]
        
        return row_count, columns

def get_sample_data(engine, table_name: str = 'youtube_trending', limit: int = 5):
    """Get a sample of data from the table."""
    with engine.connect() as conn:
        result = conn.execute(
            text(f"""
                SELECT 
                    video_id, 
                    title, 
                    channel_title, 
                    view_count,
                    like_count,
                    comment_count,
                    published_at
                FROM {table_name}
                ORDER BY view_count DESC
                LIMIT {limit}
            """)
        )
        return pd.DataFrame(
            result.fetchall(),
            columns=['video_id', 'title', 'channel', 'views', 'likes', 'comments', 'published']
        )

def main():
    """Main function to verify data in the database."""
    try:
        # Load configuration
        config = load_config()
        if not config:
            print("Error: Could not load configuration")
            return
        
        # Create database connection
        engine = get_db_connection(config)
        
        # Get table information
        print("\n=== Database Verification ===\n")
        row_count, columns = get_table_info(engine)
        print(f"Table 'youtube_trending' has {row_count} rows")
        
        # Display column information
        print("\nTable columns:")
        for col in columns:
            print(f"- {col}")
        
        # Display sample data
        print("\nSample data (top 5 by view count):")
        sample_data = get_sample_data(engine)
        print("\n" + "-"*100)
        for _, row in sample_data.iterrows():
            print(f"\nTitle: {row['title']}")
            print(f"Channel: {row['channel']}")
            print(f"Views: {row['views']:,}")
            print(f"Likes: {row['likes']:,}" if pd.notna(row['likes']) else "Likes: N/A")
            print(f"Comments: {row['comments']:,}" if pd.notna(row['comments']) else "Comments: N/A")
            print(f"Published: {row['published']}" if pd.notna(row['published']) else "Published: N/A")
            print("-"*100)
        
        # Display some statistics
        print("\nStatistics:")
        stats = sample_data.describe(include='all', datetime_is_numeric=True)
        print(stats)
        
    except Exception as e:
        print(f"Error: {e}")
    finally:
        if 'engine' in locals():
            engine.dispose()

if __name__ == "__main__":
    main()
