import psycopg2
from psycopg2 import OperationalError

def test_connection():
    try:
        # Try connecting with the credentials from your config
        conn = psycopg2.connect(
            dbname="postgres",  # Connect to default database first
            user="postgres",
            password="suhi5213",  # Using the new password
            host="localhost",
            port="5432"
        )
        print("Successfully connected to PostgreSQL!")
        conn.close()
        return True
    except OperationalError as e:
        print(f"Error connecting to PostgreSQL: {e}")
        return False

if __name__ == "__main__":
    test_connection()
