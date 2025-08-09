import os
import sys
import json
import logging
from datetime import datetime, timedelta
from pathlib import Path

from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.hooks.base import BaseHook
from airflow.exceptions import AirflowException
from sqlalchemy import create_engine

# Add project root to Python path for module imports
project_root = str(Path(__file__).parent.parent)
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from scripts.extract import get_trending_videos
from scripts.transform import transform_data
from scripts.load import load_data_to_db, test_connection

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def get_config():
    """
    Load configuration from config file with fallback to environment variables.
    
    Returns:
        dict: Configuration dictionary
    """
    try:
        config_path = Path(__file__).parent.parent / 'config' / 'config.json'
        with open(config_path) as f:
            config = json.load(f)
        logger.info("Successfully loaded configuration from file")
        return config
    except Exception as e:
        logger.warning(f"Error loading config file: {e}. Using environment variables.")
        return {}

def get_db_connection():
    """
    Get database connection details with fallback mechanisms.
    
    Order of precedence:
    1. Airflow connection
    2. Environment variables
    3. Default values
    
    Returns:
        dict: Database connection details
    """
    try:
        # Try to get connection from Airflow
        conn = BaseHook.get_connection('postgres_default')
        logger.info("Using database connection from Airflow")
        return {
            'host': conn.host or 'localhost',
            'database': conn.schema or 'youtube_trending',
            'user': conn.login or 'postgres',
            'password': conn.password or 'suhi5213',
            'port': conn.port or 5432
        }
    except Exception as e:
        logger.warning(f"Could not get Airflow connection: {e}")
        
    # Fallback to environment variables
    logger.info("Falling back to environment variables for database connection")
    return {
        'host': os.getenv('DB_HOST', 'localhost'),
        'database': os.getenv('DB_NAME', 'youtube_trending'),
        'user': os.getenv('DB_USER', 'postgres'),
        'password': os.getenv('DB_PASSWORD', 'suhi5213'),
        'port': int(os.getenv('DB_PORT', 5432))
    }

def test_db_connection():
    """Test the database connection before running the ETL."""
    try:
        conn_details = get_db_connection()
        if not test_connection(conn_details):
            raise AirflowException("Database connection test failed")
        logger.info("Database connection test successful")
    except Exception as e:
        logger.error(f"Database connection test failed: {e}")
        raise

def run_etl():
    """
    Main ETL function to extract, transform, and load YouTube trending data.
    """
    try:
        # Load configuration
        config = get_config()
        
        # Get API key with fallback
        api_key = os.getenv('YOUTUBE_API_KEY') or config.get('youtube', {}).get('api_key')
        if not api_key:
            raise ValueError("YouTube API key not found in config or environment variables")
        
        # Get settings with defaults
        region_code = config.get('settings', {}).get('region_code', 'IN')
        max_results = config.get('settings', {}).get('max_results', 50)
        
        logger.info(f"Starting ETL process for region: {region_code}, max_results: {max_results}")
        
        # Extract data
        logger.info("Extracting trending videos...")
        raw_data = get_trending_videos(
            api_key=api_key,
            region_code=region_code,
            max_results=max_results
        )
        
        if not raw_data or 'items' not in raw_data or not raw_data['items']:
            raise ValueError("No data returned from YouTube API")
        
        logger.info(f"Extracted {len(raw_data['items'])} videos")
        
        # Transform data
        logger.info("Transforming data...")
        df = transform_data(raw_data)
        
        if df.empty:
            raise ValueError("No data after transformation")
        
        logger.info(f"Transformed {len(df)} records")
        
        # Get DB connection details
        conn_details = get_db_connection()
        
        # Test DB connection
        if not test_connection(conn_details):
            raise AirflowException("Database connection test failed before loading data")
        
        # Load data
        logger.info("Loading data to database...")
        load_data_to_db(df, conn_details)
        
        logger.info("ETL process completed successfully!")
        
    except Exception as e:
        logger.error(f"Error in ETL process: {str(e)}", exc_info=True)
        raise AirflowException(f"ETL process failed: {str(e)}")

# Default arguments for the DAG
default_args = {
    'owner': 'airflow',
    'depends_on_past': False,
    'start_date': datetime(2024, 1, 1),
    'email': ['admin@example.com'],  # Update with your email
    'email_on_failure': True,
    'email_on_retry': True,
    'retries': 3,
    'retry_delay': timedelta(minutes=5),
    'retry_exponential_backoff': True,
    'max_retry_delay': timedelta(minutes=30),
}

# Define the DAG
with DAG(
    dag_id='youtube_trending_etl',
    default_args=default_args,
    description='ETL pipeline for YouTube trending videos',
    schedule_interval='0 12 * * *',  # Run daily at 12:00 PM UTC (5:30 PM IST)
    catchup=False,
    max_active_runs=1,
    tags=['youtube', 'etl', 'trending', 'data_pipeline'],
) as dag:
    
    # Define tasks
    test_db_connection_task = PythonOperator(
        task_id='test_db_connection',
        python_callable=test_db_connection,
        doc_md="""
        ### Test Database Connection
        Tests the connection to the PostgreSQL database before running the ETL.
        """
    )
    
    etl_task = PythonOperator(
        task_id='run_youtube_etl',
        python_callable=run_etl,
        doc_md="""
        ### ETL Task
        Extracts trending videos from YouTube, transforms the data, and loads it into PostgreSQL.
        """
    )
    
    # Set task dependencies
    test_db_connection_task >> etl_task
    
    # Add documentation
    dag.doc_md = """
    ## YouTube Trending Videos ETL Pipeline
    
    This DAG automates the extraction of trending YouTube videos data, its transformation,
    and loading into a PostgreSQL database.
    
    ### Schedule
    - Runs daily at 5:30 PM IST (12:00 PM UTC)
    - No catchup to prevent duplicate runs
    - Maximum of 1 active run at a time
    
    ### Tasks
    1. `test_db_connection`: Verifies database connectivity
    2. `run_youtube_etl`: Performs the ETL process
    
    ### Error Handling
    - Retries 3 times with exponential backoff
    - Sends email on failure (configure SMTP in Airflow)
    - Detailed logging for troubleshooting
    """
