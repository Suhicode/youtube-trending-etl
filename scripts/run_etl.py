#!/usr/bin/env python3
"""
Standalone ETL pipeline runner for YouTube Trending Videos.

This script runs the ETL pipeline independently of Airflow for testing and development.
"""

import os
import sys
import json
import logging
import argparse
from pathlib import Path
from typing import Dict, Any, Optional

# Add the project root to the Python path
sys.path.insert(0, str(Path(__file__).parent.parent))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

def load_config(config_path: Optional[Path] = None) -> Dict[str, Any]:
    """Load configuration from file or environment variables."""
    # Default config path
    if config_path is None:
        config_path = Path(__file__).parent.parent / "config" / "config.json"
    
    try:
        with open(config_path) as f:
            config = json.load(f)
        logger.info(f"Loaded configuration from {config_path}")
        return config
    except FileNotFoundError:
        logger.warning(f"Config file not found at {config_path}, using environment variables")
        return {}
    except json.JSONDecodeError as e:
        logger.error(f"Error parsing config file {config_path}: {e}")
        return {}

def get_db_connection_details(config: Dict[str, Any]) -> Dict[str, Any]:
    """Extract database connection details from config."""
    return {
        'host': os.getenv('DB_HOST', config.get('database', {}).get('host', 'localhost')),
        'port': int(os.getenv('DB_PORT', config.get('database', {}).get('port', 5432))),
        'database': os.getenv('DB_NAME', config.get('database', {}).get('name', 'youtube_trending')),
        'user': os.getenv('DB_USER', config.get('database', {}).get('user', 'youtube_etl')),
        'password': os.getenv('DB_PASSWORD', config.get('database', {}).get('password', ''))
    }

def run_etl(config_path: Optional[Path] = None, max_results: int = 10, dry_run: bool = False):
    """Run the ETL pipeline.
    
    Args:
        config_path: Path to the config file
        max_results: Maximum number of videos to process
        dry_run: If True, don't load data into the database
    """
    try:
        # Import here to avoid circular imports
        from scripts.extract import get_trending_videos
        from scripts.transform import transform_data
        from scripts.load import load_data_to_db, test_connection
        
        # Load configuration
        config = load_config(config_path)
        
        # Get database connection details
        db_conn_details = get_db_connection_details(config)
        
        # Test database connection
        if not dry_run and not test_connection(db_conn_details):
            logger.error("Database connection test failed")
            sys.exit(1)
        
        # Extract data
        logger.info(f"Extracting up to {max_results} trending videos...")
        api_key = os.getenv('YOUTUBE_API_KEY', config.get('youtube', {}).get('api_key'))
        if not api_key or api_key == 'YOUR_YOUTUBE_API_KEY':
            logger.error("YouTube API key not found. Please set YOUTUBE_API_KEY environment variable or update config.json")
            sys.exit(1)
            
        region_code = config.get('settings', {}).get('region_code', 'IN')
        raw_data = get_trending_videos(
            api_key=api_key,
            region_code=region_code,
            max_results=max_results
        )
        
        if not raw_data or 'items' not in raw_data or not raw_data['items']:
            logger.error("No data returned from YouTube API")
            sys.exit(1)
        
        logger.info(f"Extracted {len(raw_data['items'])} videos")
        
        # Transform data
        logger.info("Transforming data...")
        df = transform_data(raw_data)
        
        if df.empty:
            logger.error("No data after transformation")
            sys.exit(1)
        
        logger.info(f"Transformed {len(df)} records"
                   f"\nSample data:\n{df[['video_id', 'title', 'channel_title', 'view_count']].head()}")
        
        # Load data
        if not dry_run:
            logger.info("Loading data into database...")
            load_data_to_db(df, db_conn_details)
            logger.info("Data loaded successfully!")
        else:
            logger.info("Dry run: Skipping database load")
        
        return True
        
    except Exception as e:
        logger.error(f"Error in ETL pipeline: {e}", exc_info=True)
        return False

def parse_args():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(description='Run YouTube Trending ETL pipeline')
    parser.add_argument(
        '--config',
        type=Path,
        help='Path to config file (default: config/config.json)'
    )
    parser.add_argument(
        '--max-results',
        type=int,
        default=10,
        help='Maximum number of videos to process (default: 10)'
    )
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Run without loading data into the database'
    )
    parser.add_argument(
        '--debug',
        action='store_true',
        help='Enable debug logging'
    )
    return parser.parse_args()

def main():
    """Main function to run the ETL pipeline."""
    args = parse_args()
    
    # Set log level
    if args.debug:
        logging.getLogger().setLevel(logging.DEBUG)
        logger.debug("Debug logging enabled")
    
    # Run the ETL pipeline
    success = run_etl(
        config_path=args.config,
        max_results=args.max_results,
        dry_run=args.dry_run
    )
    
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()
