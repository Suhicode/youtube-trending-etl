#!/usr/bin/env python3
"""
Airflow setup script for YouTube Trending ETL pipeline.

This script helps set up the Airflow environment, create necessary connections,
and test the ETL pipeline.
"""

import os
import sys
import json
import logging
import subprocess
from pathlib import Path
from typing import Dict, Any, Optional

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

def check_airflow_installed() -> bool:
    """Check if Airflow is installed and available in PATH."""
    try:
        subprocess.run(
            ["airflow", "version"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=True
        )
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        return False

def initialize_airflow(home_dir: Path):
    """Initialize Airflow home directory and database."""
    # Set AIRFLOW_HOME environment variable
    os.environ["AIRFLOW_HOME"] = str(home_dir)
    
    # Create the directory if it doesn't exist
    home_dir.mkdir(parents=True, exist_ok=True)
    
    # Check if Airflow is already initialized
    if (home_dir / "airflow.cfg").exists():
        logger.info(f"Airflow is already initialized in {home_dir}")
        return
    
    logger.info(f"Initializing Airflow in {home_dir}")
    
    try:
        # Initialize the database
        subprocess.run(
            ["airflow", "db", "init"],
            check=True,
            env=os.environ
        )
        logger.info("Airflow database initialized successfully")
        
        # Create default connections
        setup_default_connections()
        
        # Create an admin user
        create_airflow_user()
        
    except subprocess.CalledProcessError as e:
        logger.error(f"Error initializing Airflow: {e}")
        sys.exit(1)

def setup_default_connections():
    """Set up default Airflow connections."""
    try:
        # PostgreSQL connection
        subprocess.run(
            [
                "airflow", "connections", "add",
                "postgres_default",
                "--conn-type", "postgres",
                "--conn-host", "localhost",
                "--conn-login", "youtube_etl",
                "--conn-password", "your_password_here",  # Should be from config
                "--conn-schema", "youtube_trending",
                "--conn-port", "5432"
            ],
            check=True,
            env=os.environ
        )
        logger.info("Default PostgreSQL connection added")
        
        # YouTube API connection (stored as a variable)
        subprocess.run(
            [
                "airflow", "variables", "set",
                "youtube_api_key", "YOUR_YOUTUBE_API_KEY"
            ],
            check=True,
            env=os.environ
        )
        logger.info("YouTube API key variable set")
        
    except subprocess.CalledProcessError as e:
        logger.warning(f"Warning: Could not set up default connections: {e}")
        logger.warning("You may need to set these up manually in the Airflow UI")

def create_airflow_user():
    """Create an Airflow admin user."""
    try:
        subprocess.run(
            [
                "airflow", "users", "create",
                "--username", "admin",
                "--firstname", "Admin",
                "--lastname", "User",
                "--role", "Admin",
                "--email", "admin@example.com",
                "--password", "admin"  # In production, use a secure password
            ],
            check=True,
            env=os.environ
        )
        logger.info("Airflow admin user created")
    except subprocess.CalledProcessError as e:
        logger.warning(f"Warning: Could not create admin user: {e}")
        logger.warning("You may need to create a user manually with: "
                     "'airflow users create' command")

def test_etl_pipeline():
    """Test the ETL pipeline with a sample run."""
    logger.info("Testing ETL pipeline with a sample run...")
    
    try:
        # Import the ETL components
        from extract import get_trending_videos
        from transform import transform_data
        from load import load_data_to_db, test_connection
        
        # Test database connection
        conn_details = {
            'host': 'localhost',
            'port': 5432,
            'database': 'youtube_trending',
            'user': 'youtube_etl',
            'password': 'your_password_here'  # Should be from config
        }
        
        if not test_connection(conn_details):
            logger.error("Database connection test failed")
            return False
        
        # Test data extraction
        logger.info("Testing data extraction...")
        api_key = os.getenv('YOUTUBE_API_KEY', 'YOUR_YOUTUBE_API_KEY')
        raw_data = get_trending_videos(api_key, max_results=5)
        
        if not raw_data or 'items' not in raw_data or not raw_data['items']:
            logger.error("No data returned from YouTube API")
            return False
        
        logger.info(f"Successfully extracted {len(raw_data['items'])} videos")
        
        # Test data transformation
        logger.info("Testing data transformation...")
        df = transform_data(raw_data)
        
        if df.empty:
            logger.error("No data after transformation")
            return False
        
        logger.info(f"Successfully transformed {len(df)} records")
        
        # Test data loading
        logger.info("Testing data loading...")
        load_data_to_db(df, conn_details)
        
        logger.info("ETL pipeline test completed successfully!")
        return True
        
    except Exception as e:
        logger.error(f"Error testing ETL pipeline: {e}", exc_info=True)
        return False

def main():
    """Main function to set up Airflow and test the ETL pipeline."""
    # Set up paths
    project_root = Path(__file__).parent.parent
    airflow_home = project_root / "airflow"
    
    # Check if Airflow is installed
    if not check_airflow_installed():
        logger.error(
            "Airflow is not installed. Please install it with:\n"
            "pip install 'apache-airflow[postgres]'"
        )
        sys.exit(1)
    
    # Initialize Airflow
    initialize_airflow(airflow_home)
    
    # Test the ETL pipeline
    if test_etl_pipeline():
        logger.info("""
        Setup completed successfully! 🎉
        
        To start the Airflow web server, run:
            export AIRFLOW_HOME=$(pwd)/airflow
            airflow webserver --port 8080 -D
        
        In a new terminal, start the scheduler:
            export AIRFLOW_HOME=$(pwd)/airflow
            airflow scheduler -D
        
        Then open your browser to:
            http://localhost:8080
            
        Use these credentials to log in:
            Username: admin
            Password: admin
        """)
    else:
        logger.error("ETL pipeline test failed. Please check the logs above for details.")
        sys.exit(1)

if __name__ == "__main__":
    main()
