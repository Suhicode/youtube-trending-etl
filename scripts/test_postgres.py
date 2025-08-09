#!/usr/bin/env python3
"""Test PostgreSQL connection with the provided credentials."""

import psycopg2
import sys

def test_connection():
    """Test PostgreSQL connection with the given credentials."""
    try:
        # Connection parameters
        conn_params = {
            'host': 'localhost',
            'port': 5432,
            'database': 'airflow',
            'user': 'postgres',
            'password': '@Suhi5213'
        }
        
        # Try to connect
        print("Attempting to connect to PostgreSQL database...")
        conn = psycopg2.connect(**conn_params)
        
        # If connection is successful
        print("✅ Successfully connected to PostgreSQL!")
        
        # Get PostgreSQL version
        cur = conn.cursor()
        cur.execute('SELECT version()')
        version = cur.fetchone()
        print(f"PostgreSQL version: {version[0]}")
        
        # Close communication with the database
        cur.close()
        conn.close()
        return True
        
    except Exception as e:
        print(f"❌ Error connecting to PostgreSQL: {e}")
        return False

if __name__ == "__main__":
    test_connection()
