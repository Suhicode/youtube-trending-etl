#!/usr/bin/env python3
"""Test database connection and list tables."""

import psycopg2
import logging
from pathlib import Path
import json
import sys

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def load_config():
    """Load database configuration from config file."""
    try:
        config_path = Path(__file__).parent.parent / "config" / "config.json"
        with open(config_path) as f:
            config = json.load(f)
        return config.get('database', {})
    except Exception as e:
        logger.error(f"Error loading config: {e}")
        return {}

def test_connection():
    """Test database connection and list tables."""
    config = load_config()
    if not config:
        logger.error("Could not load database configuration")
        return False
    
    try:
        # Connect to the database
        conn = psycopg2.connect(
            host=config.get('host', 'localhost'),
            port=config.get('port', 5432),
            dbname=config.get('name', 'youtube_trending'),
            user=config.get('user', 'postgres'),
            password=config.get('password', '')
        )
        
        # Create a cursor
        cursor = conn.cursor()
        
        # List all tables
        cursor.execute("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'public'
        """)
        
        tables = cursor.fetchall()
        logger.info("\n=== Database Connection Successful ===")
        logger.info(f"Database: {config.get('name')}")
        logger.info(f"User: {config.get('user')}")
        logger.info(f"Host: {config.get('host')}:{config.get('port')}")
        logger.info("\n=== Tables in database ===")
        
        if tables:
            for table in tables:
                logger.info(f"- {table[0]}")
                
                # Show table structure
                cursor.execute(f"""
                    SELECT column_name, data_type 
                    FROM information_schema.columns 
                    WHERE table_name = '{table[0]}'
                """)
                columns = cursor.fetchall()
                for col in columns:
                    logger.info(f"  - {col[0]} ({col[1]})")
        else:
            logger.info("No tables found in the database.")
            
        cursor.close()
        conn.close()
        return True
        
    except Exception as e:
        logger.error(f"Database connection failed: {e}")
        return False

if __name__ == "__main__":
    test_connection()
