import logging
import sys
from typing import Dict, Any, Optional
from datetime import datetime
import psycopg2
from psycopg2 import sql
from psycopg2.extras import execute_values
import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError

# Configure logging
logger = logging.getLogger(__name__)

def create_database_engine(conn_details: Dict[str, Any]):
    """Create a SQLAlchemy database engine."""
    try:
        db_url = f"postgresql://{conn_details['user']}:{conn_details['password']}@{conn_details['host']}:{conn_details['port']}/{conn_details['database']}"
        return create_engine(db_url, pool_pre_ping=True)
    except Exception as e:
        logger.error(f"Error creating database engine: {e}")
        raise

def create_table_if_not_exists(conn, table_name: str = 'youtube_trending'):
    """Create the youtube_trending table if it doesn't exist."""
    create_table_sql = f"""
    CREATE TABLE IF NOT EXISTS {table_name} (
        id SERIAL PRIMARY KEY,
        video_id TEXT UNIQUE NOT NULL,
        title TEXT,
        description TEXT,
        category_id INTEGER,
        tags TEXT[],
        published_at TIMESTAMP WITH TIME ZONE,
        channel_id TEXT,
        channel_title TEXT,
        thumbnail_url TEXT,
        view_count BIGINT,
        like_count BIGINT,
        dislike_count BIGINT,
        favorite_count BIGINT,
        comment_count BIGINT,
        like_view_ratio FLOAT,
        comment_view_ratio FLOAT,
        duration TEXT,
        definition TEXT,
        caption BOOLEAN,
        licensed_content BOOLEAN,
        region_code TEXT,
        etl_timestamp TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
        raw_data TEXT,
        created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
    );
    
    -- Create index on frequently queried columns
    CREATE INDEX IF NOT EXISTS idx_video_id ON {table_name}(video_id);
    CREATE INDEX IF NOT EXISTS idx_channel_id ON {table_name}(channel_id);
    CREATE INDEX IF NOT EXISTS idx_published_at ON {table_name}(published_at);
    CREATE INDEX IF NOT EXISTS idx_view_count ON {table_name}(view_count);
    """
    
    try:
        # Check if this is a SQLAlchemy connection
        if hasattr(conn, 'execute'):
            # It's a SQLAlchemy connection
            with conn.begin():
                conn.execute(text(create_table_sql))
        else:
            # It's a psycopg2 connection
            with conn.cursor() as cur:
                cur.execute(create_table_sql)
            conn.commit()
            
        logger.info(f"Ensured table {table_name} exists with proper schema")
        
    except Exception as e:
        logger.error(f"Error creating table {table_name}: {e}")
        # For SQLAlchemy connections, the error will be re-raised automatically
        if not hasattr(conn, 'execute'):
            # Only try to rollback for psycopg2 connections
            try:
                conn.rollback()
            except:
                pass  # Ignore rollback errors
        raise

def load_data_to_db(df: pd.DataFrame, conn_details: Dict[str, Any], table_name: str = 'youtube_trending'):
    """
    Load transformed data into the PostgreSQL database.
    
    Args:
        df: DataFrame containing the transformed data
        conn_details: Dictionary containing database connection details
        table_name: Name of the target table
        
    Raises:
        ValueError: If the input DataFrame is empty
        SQLAlchemyError: If there's an error during database operations
    """
    if df.empty:
        logger.warning("No data to load: DataFrame is empty")
        return
    
    logger.info(f"Starting to load {len(df)} records to {table_name}")
    
    # Convert DataFrame to list of tuples for batch insert
    columns = [
        'video_id', 'title', 'description', 'category_id', 'tags',
        'published_at', 'channel_id', 'channel_title', 'thumbnail_url',
        'view_count', 'like_count', 'dislike_count', 'favorite_count',
        'comment_count', 'like_view_ratio', 'comment_view_ratio',
        'duration', 'definition', 'caption', 'licensed_content',
        'region_code', 'etl_timestamp', 'raw_data'
    ]
    
    # Ensure all required columns exist in the DataFrame
    missing_cols = set(columns) - set(df.columns)
    if missing_cols:
        for col in missing_cols:
            if col == 'dislike_count':
                df[col] = 0  # YouTube no longer provides dislike count
            elif col == 'favorite_count':
                df[col] = 0  # This might not be available
            else:
                df[col] = None
    
    # Convert DataFrame to list of tuples
    records = [tuple(x) for x in df[columns].to_numpy()]
    
    # Create the SQL query for upsert
    insert_sql = f"""
    INSERT INTO {table_name} (
        video_id, title, description, category_id, tags, published_at,
        channel_id, channel_title, thumbnail_url, view_count, like_count,
        dislike_count, favorite_count, comment_count, like_view_ratio,
        comment_view_ratio, duration, definition, caption, licensed_content,
        region_code, etl_timestamp, raw_data
    ) VALUES %s
    ON CONFLICT (video_id) DO UPDATE SET
        title = EXCLUDED.title,
        description = EXCLUDED.description,
        category_id = EXCLUDED.category_id,
        tags = EXCLUDED.tags,
        view_count = EXCLUDED.view_count,
        like_count = EXCLUDED.like_count,
        dislike_count = EXCLUDED.dislike_count,
        favorite_count = EXCLUDED.favorite_count,
        comment_count = EXCLUDED.comment_count,
        like_view_ratio = EXCLUDED.like_view_ratio,
        comment_view_ratio = EXCLUDED.comment_view_ratio,
        duration = EXCLUDED.duration,
        definition = EXCLUDED.definition,
        caption = EXCLUDED.caption,
        licensed_content = EXCLUDED.licensed_content,
        region_code = EXCLUDED.region_code,
        etl_timestamp = EXCLUDED.etl_timestamp,
        raw_data = EXCLUDED.raw_data,
        updated_at = CURRENT_TIMESTAMP
    """
    
    # Use SQLAlchemy for connection pooling and better error handling
    engine = create_database_engine(conn_details)
    connection = None
    
    try:
        # Create a new connection for the entire operation
        connection = engine.connect()
        
        # Create table if not exists
        create_table_if_not_exists(connection, table_name)
        
        # Get raw DBAPI connection for execute_values
        with connection.connection.cursor() as cursor:
            execute_values(
                cursor,
                insert_sql,
                records,
                template="""(
                    %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                    %s, %s, %s
                )""",
                page_size=100
            )
        
        # Commit the transaction
        connection.connection.commit()
        logger.info(f"Successfully loaded {len(records)} records into {table_name}")
        
    except SQLAlchemyError as e:
        logger.error(f"Database error occurred: {e}")
        if connection is not None and connection.connection is not None:
            connection.connection.rollback()
        raise
    except Exception as e:
        logger.error(f"Unexpected error during data loading: {e}")
        if connection is not None and connection.connection is not None:
            connection.connection.rollback()
        raise
    finally:
        # Close the connection if it was opened
        if connection is not None:
            connection.close()
        # Dispose of the engine
        if 'engine' in locals():
            engine.dispose()

def test_connection(conn_details: Dict[str, Any]) -> bool:
    """Test the database connection."""
    try:
        engine = create_database_engine(conn_details)
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception as e:
        logger.error(f"Database connection test failed: {e}")
        return False
    finally:
        if 'engine' in locals():
            engine.dispose()
