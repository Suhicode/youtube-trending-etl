#!/usr/bin/env python3
"""
Initialize database tables for YouTube Trending ETL.

This script creates all necessary tables and indexes for the YouTube Trending Videos ETL pipeline.
It checks for existing tables and only creates them if they don't exist.
"""

import psycopg2
import logging
from pathlib import Path
import json
import sys
from typing import Dict, Any, Optional, Tuple
from datetime import datetime

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('init_tables.log')
    ]
)
logger = logging.getLogger(__name__)

def load_config() -> Dict[str, Any]:
    """
    Load database configuration from config file.
    
    Returns:
        Dict containing database configuration parameters
    """
    try:
        # First try to load from config.json, fall back to config.example.json if not found
        config_dir = Path(__file__).parent.parent / "config"
        config_path = config_dir / "config.json"
        
        if not config_path.exists():
            example_path = config_dir / "config.example.json"
            logger.warning(f"config.json not found, using example config at {example_path}")
            config_path = example_path
            
        with open(config_path) as f:
            config = json.load(f)
            
        db_config = config.get('database', {})
        
        # Validate required fields
        required_fields = ['host', 'port', 'name', 'user', 'password']
        for field in required_fields:
            if field not in db_config or not db_config[field]:
                logger.warning(f"Missing required database config field: {field}")
                
        return db_config
        
    except json.JSONDecodeError as e:
        logger.error(f"Error parsing config file {config_path}: {e}")
        return {}
    except Exception as e:
        logger.error(f"Error loading config: {e}")
        return {}

def get_database_connection(config: Dict[str, Any]) -> Tuple[Optional[psycopg2.extensions.connection], Optional[psycopg2.extensions.cursor]]:
    """
    Establish a connection to the PostgreSQL database.
    
    Args:
        config: Dictionary containing database connection parameters
        
    Returns:
        Tuple of (connection, cursor) or (None, None) if connection fails
    """
    try:
        conn = psycopg2.connect(
            host=config.get('host', 'localhost'),
            port=config.get('port', 5432),
            dbname=config.get('name', 'youtube_trending'),
            user=config.get('user', 'postgres'),
            password=config.get('password', '')
        )
        conn.autocommit = True
        cursor = conn.cursor()
        logger.info("Successfully connected to the database")
        return conn, cursor
    except Exception as e:
        logger.error(f"Error connecting to database: {e}")
        return None, None

def table_exists(cursor: psycopg2.extensions.cursor, table_name: str) -> bool:
    """
    Check if a table exists in the database.
    
    Args:
        cursor: Database cursor
        table_name: Name of the table to check
        
    Returns:
        bool: True if table exists, False otherwise
    """
    try:
        cursor.execute(
            """
            SELECT EXISTS (
                SELECT FROM information_schema.tables 
                WHERE table_schema = 'public' 
                AND table_name = %s
            );
            """,
            (table_name,)
        )
        return cursor.fetchone()[0]
    except Exception as e:
        logger.error(f"Error checking if table {table_name} exists: {e}")
        return False

def create_tables() -> bool:
    """
    Create the necessary tables in the database if they don't exist.
    
    Returns:
        bool: True if all tables were created successfully, False otherwise
    """
    logger.info("Starting database initialization...")
    
    # Load configuration
    config = load_config()
    if not config:
        logger.error("❌ Could not load database configuration")
        return False
    
    # Connect to the database
    conn, cursor = get_database_connection(config)
    if not conn or not cursor:
        logger.error("❌ Failed to establish database connection")
        return False
    
    try:
        # SQL commands to create tables
        sql_commands = [
            """
            CREATE TABLE IF NOT EXISTS youtube_videos (
                video_id VARCHAR(50) NOT NULL,
                title TEXT NOT NULL,
                channel_id VARCHAR(50) NOT NULL,
                channel_title TEXT NOT NULL,
                category_id INTEGER,
                trending_date TIMESTAMP WITH TIME ZONE,
                publish_time TIMESTAMP WITH TIME ZONE,
                tags TEXT[],
                view_count BIGINT,
                like_count BIGINT,
                dislike_count BIGINT,
                favorite_count BIGINT,
                comment_count BIGINT,
                thumbnail_url TEXT,
                comments_disabled BOOLEAN,
                ratings_disabled BOOLEAN,
                description TEXT,
                region_code VARCHAR(10) NOT NULL,
                duration TEXT,
                definition TEXT,
                caption BOOLEAN,
                licensed_content BOOLEAN,
                like_view_ratio FLOAT,
                comment_view_ratio FLOAT,
                etl_timestamp TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
                last_updated TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (video_id, region_code)
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS etl_logs (
                id SERIAL PRIMARY KEY,
                process_name VARCHAR(100) NOT NULL,
                status VARCHAR(20) NOT NULL,
                records_processed INTEGER DEFAULT 0,
                start_time TIMESTAMP WITH TIME ZONE NOT NULL,
                end_time TIMESTAMP WITH TIME ZONE,
                error_message TEXT,
                created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
            );
            """
        ]
        
        # SQL commands to create indexes
        index_commands = [
            "CREATE INDEX IF NOT EXISTS idx_youtube_videos_video_id ON youtube_videos(video_id);",
            "CREATE INDEX IF NOT EXISTS idx_youtube_videos_channel_id ON youtube_videos(channel_id);",
            "CREATE INDEX IF NOT EXISTS idx_youtube_videos_trending_date ON youtube_videos(trending_date);",
            "CREATE INDEX IF NOT EXISTS idx_youtube_videos_region_code ON youtube_videos(region_code);",
            "CREATE INDEX IF NOT EXISTS idx_etl_logs_process_name ON etl_logs(process_name);",
            "CREATE INDEX IF NOT EXISTS idx_etl_logs_status ON etl_logs(status);",
            "CREATE INDEX IF NOT EXISTS idx_etl_logs_created_at ON etl_logs(created_at);"
        ]
        
        # Execute table creation commands
        for command in sql_commands:
            try:
                cursor.execute(command)
                logger.info("✅ Successfully executed table creation command")
            except Exception as e:
                logger.error(f"❌ Error executing table creation command: {e}")
                return False
        
        # Execute index creation commands
        for command in index_commands:
            try:
                cursor.execute(command)
                logger.info(f"✅ Successfully created index: {command.split('ON')[1].split('(')[0].strip()}")
            except Exception as e:
                logger.warning(f"⚠️ Warning creating index: {e}")
        
        # Verify tables were created
        required_tables = ['youtube_videos', 'etl_logs']
        missing_tables = []
        
        for table in required_tables:
            if not table_exists(cursor, table):
                missing_tables.append(table)
        
        if missing_tables:
            logger.error(f"❌ The following tables were not created: {', '.join(missing_tables)}")
            return False
        
        logger.info("\n✅ Database initialization completed successfully!")
        return True
        
    except Exception as e:
        logger.error(f"❌ Error during database initialization: {e}")
        return False
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

if __name__ == "__main__":
    create_tables()
