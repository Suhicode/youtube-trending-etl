#!/usr/bin/env python3
"""
Setup script for YouTube Trending ETL pipeline.

This script helps set up the development environment, install dependencies,
and configure the project.
"""

import os
import sys
import subprocess
import logging
import platform
from pathlib import Path
from typing import List, Optional, Dict, Any

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

class SetupError(Exception):
    """Custom exception for setup errors."""
    pass

def run_command(command: List[str], cwd: Optional[Path] = None) -> bool:
    """Run a shell command and return True if successful."""
    logger.info(f"Running: {' '.join(command)}")
    try:
        subprocess.run(
            command,
            check=True,
            cwd=str(cwd) if cwd else None,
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

def check_python_version() -> bool:
    """Check if Python version is 3.8 or higher."""
    required_version = (3, 8)
    if sys.version_info < required_version:
        logger.error(
            f"Python {required_version[0]}.{required_version[1]}+ is required. "
            f"You have Python {sys.version_info.major}.{sys.version_info.minor}."
        )
        return False
    return True

def create_virtualenv(venv_dir: Path) -> bool:
    """Create a Python virtual environment."""
    if venv_dir.exists():
        logger.info(f"Virtual environment already exists at {venv_dir}")
        return True
    
    logger.info(f"Creating virtual environment at {venv_dir}")
    return run_command([sys.executable, "-m", "venv", str(venv_dir)])

def install_dependencies(venv_dir: Path) -> bool:
    """Install project dependencies using pip."""
    pip = venv_dir / "Scripts" / "pip"
    if platform.system() != "Windows":
        pip = venv_dir / "bin" / "pip"
    
    if not pip.exists():
        logger.error(f"pip not found at {pip}")
        return False
    
    requirements = Path(__file__).parent / "requirements.txt"
    if not requirements.exists():
        logger.error(f"requirements.txt not found at {requirements}")
        return False
    
    logger.info("Installing dependencies...")
    return run_command([str(pip), "install", "-r", str(requirements)])

def setup_pre_commit_hooks(venv_dir: Path) -> bool:
    """Set up pre-commit hooks."""
    pre_commit = venv_dir / "Scripts" / "pre-commit"
    if platform.system() != "Windows":
        pre_commit = venv_dir / "bin" / "pre-commit"
    
    if not pre_commit.exists():
        logger.warning("pre-commit not found, skipping hook installation")
        return True
    
    logger.info("Setting up pre-commit hooks...")
    return run_command([str(pre_commit), "install"])

def create_env_file() -> bool:
    """Create a .env file if it doesn't exist."""
    env_file = Path(".env")
    if env_file.exists():
        logger.info(f"{env_file} already exists, skipping creation")
        return True
    
    logger.info(f"Creating {env_file} with default values")
    try:
        with open(env_file, "w") as f:
            f.write("""# YouTube Data API v3 key
YOUTUBE_API_KEY=your_youtube_api_key_here

# Database configuration
DB_HOST=localhost
DB_PORT=5432
DB_NAME=youtube_trending
DB_USER=youtube_etl
DB_PASSWORD=your_secure_password_here

# Airflow configuration
AIRFLOW_HOME=./airflow
AIRFLOW__CORE__LOAD_EXAMPLES=False
AIRFLOW__CORE__EXECUTOR=LocalExecutor
""")
        logger.info(f"Created {env_file}. Please update it with your configuration.")
        return True
    except Exception as e:
        logger.error(f"Error creating {env_file}: {e}")
        return False

def print_next_steps():
    """Print next steps for the user."""
    print("\n" + "="*80)
    print("🎉 Setup completed successfully!")
    print("="*80)
    print("\nNext steps:")
    print("1. Update the .env file with your configuration:")
    print("   - Add your YouTube Data API v3 key")
    print("   - Update database credentials if needed")
    print()
    print("2. Activate the virtual environment:")
    if platform.system() == "Windows":
        print("   .\\venv\\Scripts\\activate")
    else:
        print("   source venv/bin/activate")
    print()
    print("3. Set up the database:")
    print("   python scripts/setup_database.py --password your_admin_password --app-password your_app_password")
    print()
    print("4. Run the ETL pipeline:")
    print("   python scripts/run_etl.py --max-results 10 --dry-run")
    print()
    print("5. (Optional) Set up Airflow:")
    print("   python scripts/setup_airflow.py")
    print()
    print("For more information, see README.md")
    print("="*80 + "\n")

def main():
    """Main function to set up the development environment."""
    try:
        # Check Python version
        if not check_python_version():
            raise SetupError("Python version check failed")
        
        # Create virtual environment
        venv_dir = Path("venv")
        if not create_virtualenv(venv_dir):
            raise SetupError("Failed to create virtual environment")
        
        # Install dependencies
        if not install_dependencies(venv_dir):
            raise SetupError("Failed to install dependencies")
        
        # Set up pre-commit hooks
        if not setup_pre_commit_hooks(venv_dir):
            logger.warning("Failed to set up pre-commit hooks")
        
        # Create .env file
        if not create_env_file():
            raise SetupError("Failed to create .env file")
        
        # Print next steps
        print_next_steps()
        
    except SetupError as e:
        logger.error(f"Setup failed: {e}")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Unexpected error during setup: {e}", exc_info=True)
        sys.exit(1)

if __name__ == "__main__":
    main()
