#!/usr/bin/env python3
"""
Setup Airflow environment for YouTube Trending ETL.

This script helps set up the Airflow environment, including:
1. Setting AIRFLOW_HOME
2. Initializing the database
3. Creating an admin user
4. Setting up the DAGs folder
5. Configuring the webserver and scheduler
"""

import os
import sys
import subprocess
import logging
from pathlib import Path

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

class AirflowSetupError(Exception):
    """Custom exception for Airflow setup errors."""
    pass

def run_command(command, cwd=None, env=None):
    """Run a shell command and return True if successful."""
    logger.info(f"Running: {' '.join(command)}")
    try:
        subprocess.run(
            command,
            check=True,
            cwd=str(cwd) if cwd else None,
            env=env or os.environ,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        return True
    except subprocess.CalledProcessError as e:
        logger.error(f"Command failed with exit code {e.returncode}")
        if e.stdout:
            logger.error(f"Stdout: {e.stdout}")
        if e.stderr:
            logger.error(f"Stderr: {e.stderr}")
        return False

def setup_airflow_home(project_root):
    """Set up the Airflow home directory."""
    airflow_home = project_root / "airflow"
    os.environ["AIRFLOW_HOME"] = str(airflow_home)
    
    # Create the directory if it doesn't exist
    airflow_home.mkdir(exist_ok=True)
    
    # Create necessary subdirectories
    (airflow_home / "dags").mkdir(exist_ok=True, parents=True)
    (airflow_home / "logs").mkdir(exist_ok=True, parents=True)
    (airflow_home / "plugins").mkdir(exist_ok=True, parents=True)
    
    logger.info(f"Airflow home set to: {airflow_home}")
    return airflow_home

def initialize_airflow_db(airflow_home):
    """Initialize the Airflow database."""
    # Check if the database is already initialized
    if (airflow_home / "airflow.db").exists():
        logger.info("Airflow database already exists, skipping initialization")
        return True
    
    logger.info("Initializing Airflow database...")
    return run_command(["airflow", "db", "init"])

def create_airflow_user():
    """Create an Airflow admin user."""
    logger.info("Creating Airflow admin user...")
    return run_command([
        "airflow", "users", "create",
        "--username", "admin",
        "--firstname", "Admin",
        "--lastname", "User",
        "--role", "Admin",
        "--email", "admin@example.com",
        "--password", "admin"  # In production, use a secure password
    ])

def setup_airflow_connections():
    """Set up Airflow connections."""
    # Load database config
    config_path = Path(__file__).parent.parent / "config" / "config.json"
    try:
        import json
        with open(config_path) as f:
            config = json.load(f)
        db_config = config.get('database', {})
    except Exception as e:
        logger.error(f"Error loading config: {e}")
        return False
    
    # Set up PostgreSQL connection
    logger.info("Setting up PostgreSQL connection...")
    return run_command([
        "airflow", "connections", "add",
        "postgres_default",
        "--conn-type", "postgres",
        "--conn-host", db_config.get('host', 'localhost'),
        "--conn-login", db_config.get('user', 'postgres'),
        "--conn-password", db_config.get('password', ''),
        "--conn-schema", db_config.get('name', 'youtube_trending'),
        "--conn-port", str(db_config.get('port', 5432))
    ])

def copy_dags(project_root, airflow_home):
    """Copy DAGs to the Airflow DAGs folder."""
    import shutil
    src_dag = project_root / "dags" / "youtube_etl_dag.py"
    dest_dag = airflow_home / "dags" / "youtube_etl_dag.py"
    
    if not src_dag.exists():
        logger.error(f"Source DAG file not found: {src_dag}")
        return False
    
    try:
        shutil.copy2(src_dag, dest_dag)
        logger.info(f"Copied DAG to {dest_dag}")
        return True
    except Exception as e:
        logger.error(f"Error copying DAG: {e}")
        return False

def main():
    """Main function to set up the Airflow environment."""
    try:
        project_root = Path(__file__).parent.parent
        
        # Set up Airflow home
        airflow_home = setup_airflow_home(project_root)
        
        # Initialize the database
        if not initialize_airflow_db(airflow_home):
            raise AirflowSetupError("Failed to initialize Airflow database")
        
        # Create admin user
        if not create_airflow_user():
            raise AirflowSetupError("Failed to create Airflow admin user")
        
        # Set up connections
        if not setup_airflow_connections():
            raise AirflowSetupError("Failed to set up Airflow connections")
        
        # Copy DAGs
        if not copy_dags(project_root, airflow_home):
            logger.warning("Warning: Failed to copy DAGs")
        
        # Print next steps
        print("\n" + "="*80)
        print("🎉 Airflow setup completed successfully!")
        print("="*80)
        print("\nNext steps:")
        print("1. Start the Airflow webserver:")
        print(f"   cd {project_root}")
        print("   set AIRFLOW_HOME=%CD%\\airflow")
        print("   airflow webserver --port 8080 -D")
        print("\n2. In a new terminal, start the scheduler:")
        print(f"   cd {project_root}")
        print("   set AIRFLOW_HOME=%CD%\\airflow")
        print("   airflow scheduler -D")
        print("\n3. Access the Airflow UI at:")
        print("   http://localhost:8080")
        print("   Username: admin")
        print("   Password: admin")
        print("\n4. Enable and trigger the 'youtube_trending_etl' DAG")
        print("="*80 + "\n")
        
        return True
        
    except Exception as e:
        logger.error(f"Airflow setup failed: {e}")
        return False

if __name__ == "__main__":
    if not main():
        sys.exit(1)
