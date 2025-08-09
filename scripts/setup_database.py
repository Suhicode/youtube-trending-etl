#!/usr/bin/env python3
"""
Database setup script for YouTube Trending ETL pipeline.

This script helps set up the required database, user, and permissions
for the YouTube Trending ETL pipeline.
"""

import argparse
import logging
import sys
import psycopg2
from psycopg2 import sql
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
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

def parse_args():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(description='Setup PostgreSQL database for YouTube ETL')
    parser.add_argument('--host', default='localhost', help='Database host')
    parser.add_argument('--port', type=int, default=5432, help='Database port')
    parser.add_argument('--user', default='postgres', help='Admin username')
    parser.add_argument('--password', required=True, help='Admin password')
    parser.add_argument('--dbname', default='youtube_trending', help='Database name')
    parser.add_argument('--app-user', default='youtube_etl', help='Application username')
    parser.add_argument('--app-password', required=True, help='Application user password')
    parser.add_argument('--drop-db', action='store_true', help='Drop database if it exists')
    parser.add_argument('--drop-user', action='store_true', help='Drop user if it exists')
    
    return parser.parse_args()

def connect_to_postgres(host: str, port: int, user: str, password: str, dbname: str = 'postgres'):
    """Connect to PostgreSQL server."""
    try:
        conn = psycopg2.connect(
            host=host,
            port=port,
            user=user,
            password=password,
            dbname=dbname
        )
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        return conn
    except Exception as e:
        logger.error(f"Error connecting to PostgreSQL: {e}")
        sys.exit(1)

def database_exists(conn, dbname: str) -> bool:
    """Check if a database exists."""
    with conn.cursor() as cur:
        cur.execute(
            "SELECT 1 FROM pg_database WHERE datname = %s",
            (dbname,)
        )
        return cur.fetchone() is not None

def user_exists(conn, username: str) -> bool:
    """Check if a database user exists."""
    with conn.cursor() as cur:
        cur.execute(
            "SELECT 1 FROM pg_user WHERE usename = %s",
            (username,)
        )
        return cur.fetchone() is not None

def create_database(conn, dbname: str, owner: str):
    """Create a new database."""
    with conn.cursor() as cur:
        logger.info(f"Creating database '{dbname}' with owner '{owner}'")
        cur.execute(
            sql.SQL("CREATE DATABASE {dbname} WITH OWNER = {owner} ENCODING = 'UTF8' LC_COLLATE = 'en_US.UTF-8' LC_CTYPE = 'en_US.UTF-8' TEMPLATE = template0")
            .format(
                dbname=sql.Identifier(dbname),
                owner=sql.Identifier(owner)
            )
        )
        logger.info(f"Database '{dbname}' created successfully")

def create_user(conn, username: str, password: str):
    """Create a new database user."""
    with conn.cursor() as cur:
        logger.info(f"Creating user '{username}'")
        cur.execute(
            sql.SQL("CREATE USER {username} WITH PASSWORD %s").format(
                username=sql.Identifier(username)
            ),
            (password,)
        )
        logger.info(f"User '{username}' created successfully")

def grant_privileges(conn, dbname: str, username: str):
    """Grant privileges to a user on a database."""
    with conn.cursor() as cur:
        logger.info(f"Granting privileges on database '{dbname}' to user '{username}'")
        # Grant all privileges on the database
        cur.execute(
            sql.SQL("GRANT ALL PRIVILEGES ON DATABASE {dbname} TO {username}").format(
                dbname=sql.Identifier(dbname),
                username=sql.Identifier(username)
            )
        )
        
        # Connect to the target database to grant schema privileges
        conn_db = connect_to_postgres(
            host=conn.info.host,
            port=conn.info.port,
            user=conn.info.user,
            password=conn.info.password,
            dbname=dbname
        )
        
        with conn_db.cursor() as cur_db:
            # Grant all privileges on all tables in the public schema
            cur_db.execute(
                sql.SQL("GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO {username}").format(
                    username=sql.Identifier(username)
                )
            )
            # Grant all privileges on all sequences in the public schema
            cur_db.execute(
                sql.SQL("GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO {username}").format(
                    username=sql.Identifier(username)
                )
            )
            # Grant all privileges on all functions in the public schema
            cur_db.execute(
                sql.SQL("GRANT ALL PRIVILEGES ON ALL FUNCTIONS IN SCHEMA public TO {username}").format(
                    username=sql.Identifier(username)
                )
            )
            # Set default privileges for future objects
            cur_db.execute(
                sql.SQL("ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON TABLES TO {username}").format(
                    username=sql.Identifier(username)
                )
            )
            cur_db.execute(
                sql.SQL("ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON SEQUENCES TO {username}").format(
                    username=sql.Identifier(username)
                )
            )
            cur_db.execute(
                sql.SQL("ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON FUNCTIONS TO {username}").format(
                    username=sql.Identifier(username)
                )
            )
        
        logger.info(f"Privileges granted successfully to user '{username}' on database '{dbname}'")

def drop_database(conn, dbname: str):
    """Drop a database if it exists."""
    if not database_exists(conn, dbname):
        logger.info(f"Database '{dbname}' does not exist, skipping drop")
        return
    
    # Disconnect all connections to the database
    with conn.cursor() as cur:
        logger.info(f"Terminating connections to database '{dbname}'")
        cur.execute(
            """
            SELECT pg_terminate_backend(pid) 
            FROM pg_stat_activity 
            WHERE datname = %s AND pid <> pg_backend_pid()
            """,
            (dbname,)
        )
    
    with conn.cursor() as cur:
        logger.info(f"Dropping database '{dbname}'")
        cur.execute(
            sql.SQL("DROP DATABASE IF EXISTS {dbname}").format(
                dbname=sql.Identifier(dbname)
            )
        )
        logger.info(f"Database '{dbname}' dropped successfully")

def drop_user(conn, username: str):
    """Drop a database user if it exists."""
    if not user_exists(conn, username):
        logger.info(f"User '{username}' does not exist, skipping drop")
        return
    
    with conn.cursor() as cur:
        logger.info(f"Dropping user '{username}'")
        cur.execute(
            sql.SQL("DROP USER IF EXISTS {username}").format(
                username=sql.Identifier(username)
            )
        )
        logger.info(f"User '{username}' dropped successfully")

def main():
    """Main function to set up the database."""
    args = parse_args()
    
    # Connect to PostgreSQL server
    conn = connect_to_postgres(
        host=args.host,
        port=args.port,
        user=args.user,
        password=args.password
    )
    
    try:
        # Drop existing database and user if requested
        if args.drop_db:
            drop_database(conn, args.dbname)
        
        if args.drop_user and args.app_user != args.user:
            drop_user(conn, args.app_user)
        
        # Create user if it doesn't exist
        if not user_exists(conn, args.app_user):
            create_user(conn, args.app_user, args.app_password)
        else:
            logger.info(f"User '{args.app_user}' already exists, skipping creation")
        
        # Create database if it doesn't exist
        if not database_exists(conn, args.dbname):
            # Create the database with the app user as owner
            create_database(conn, args.dbname, args.app_user)
            
            # Grant privileges to the app user
            grant_privileges(conn, args.dbname, args.app_user)
            
            logger.info("""
            Database setup completed successfully!
            
            You can now use the following connection details in your config.json:
            
            {
              "database": {
                "host": "%s",
                "port": %d,
                "name": "%s",
                "user": "%s",
                "password": "%s"
              }
            }
            """ % (
                args.host,
                args.port,
                args.dbname,
                args.app_user,
                args.app_password
            ))
        else:
            logger.info(f"Database '{args.dbname}' already exists, skipping creation")
    
    except Exception as e:
        logger.error(f"Error setting up database: {e}")
        sys.exit(1)
    finally:
        conn.close()

if __name__ == "__main__":
    main()
