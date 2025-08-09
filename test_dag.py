"""
Test script for the YouTube Trending ETL DAG.
This script allows you to test the DAG tasks locally without Airflow.
"""
import sys
import os
import logging
from pathlib import Path

# Add project root to Python path
project_root = str(Path(__file__).parent)
if project_root not in sys.path:
    sys.path.insert(0, project_root)

# Import DAG components
from dags.youtube_etl_dag import test_db_connection, run_etl

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def test_dag():
    """Test the DAG tasks locally."""
    try:
        logger.info("Testing database connection...")
        test_db_connection()
        
        logger.info("\nDatabase connection test passed!")
        logger.info("\nRunning ETL process...")
        
        run_etl()
        
        logger.info("\nETL process completed successfully!")
        return True
    except Exception as e:
        logger.error(f"Test failed: {str(e)}", exc_info=True)
        return False

if __name__ == "__main__":
    print("=" * 80)
    print("Testing YouTube Trending ETL DAG Locally")
    print("=" * 80)
    
    if test_dag():
        print("\n" + "=" * 40)
        print("All tests passed successfully!")
        print("=" * 40)
    else:
        print("\n" + "=" * 50)
        print("Test failed. Check the logs for details.")
        print("=" * 50)
