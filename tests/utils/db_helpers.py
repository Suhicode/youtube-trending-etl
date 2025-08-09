"""
Database testing utilities for the YouTube Trending ETL pipeline.
"""
from typing import Dict, Any, List, Optional
import psycopg2
from psycopg2 import sql
from psycopg2.extras import RealDictCursor
import logging

logger = logging.getLogger(__name__)

class TestDatabase:
    """Helper class for testing database operations."""
    
    def __init__(self, config: Dict[str, Any]):
        """Initialize with database configuration."""
        self.config = config
        self.conn = None
    
    def connect(self):
        """Establish a connection to the test database."""
        if self.conn is None or self.conn.closed:
            self.conn = psycopg2.connect(
                host=self.config['host'],
                port=self.config['port'],
                dbname=self.config['name'],
                user=self.config['user'],
                password=self.config['password']
            )
            self.conn.autocommit = True
        return self.conn
    
    def close(self):
        """Close the database connection."""
        if self.conn is not None and not self.conn.closed:
            self.conn.close()
    
    def execute_query(self, query: str, params: Optional[tuple] = None) -> List[Dict[str, Any]]:
        """Execute a query and return results as a list of dictionaries."""
        with self.connect().cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(query, params or ())
            return cursor.fetchall()
    
    def table_exists(self, table_name: str) -> bool:
        """Check if a table exists in the database."""
        query = """
        SELECT EXISTS (
            SELECT FROM information_schema.tables 
            WHERE table_schema = 'public' 
            AND table_name = %s
        );
        """
        result = self.execute_query(query, (table_name,))
        return result[0]['exists']
    
    def get_table_columns(self, table_name: str) -> List[str]:
        """Get the list of columns in a table."""
        query = """
        SELECT column_name 
        FROM information_schema.columns 
        WHERE table_schema = 'public' 
        AND table_name = %s;
        """
        result = self.execute_query(query, (table_name,))
        return [row['column_name'] for row in result]
    
    def get_row_count(self, table_name: str) -> int:
        """Get the number of rows in a table."""
        query = sql.SQL("SELECT COUNT(*) as count FROM {table}").format(
            table=sql.Identifier(table_name)
        )
        result = self.execute_query(query)
        return result[0]['count'] if result else 0
    
    def clear_table(self, table_name: str):
        """Remove all rows from a table."""
        query = sql.SQL("TRUNCATE TABLE {} CASCADE").format(
            sql.Identifier(table_name)
        )
        with self.connect().cursor() as cursor:
            cursor.execute(query)
    
    def drop_table(self, table_name: str):
        """Drop a table if it exists."""
        if self.table_exists(table_name):
            query = sql.SQL("DROP TABLE {} CASCADE").format(
                sql.Identifier(table_name)
            )
            with self.connect().cursor() as cursor:
                cursor.execute(query)
    
    def __enter__(self):
        """Context manager entry."""
        self.connect()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()

def create_test_tables(db: TestDatabase):
    """Create test tables in the database."""
    # Create youtube_videos table
    db.execute_query("""
    CREATE TABLE IF NOT EXISTS youtube_videos (
        video_id VARCHAR(50) NOT NULL,
        title TEXT NOT NULL,
        channel_id VARCHAR(50) NOT NULL,
        channel_title TEXT NOT NULL,
        category_id INTEGER,
        trending_date TIMESTAMP WITH TIME ZONE,
        publish_time TIMESTAMP WITH TIME ZONE,
        tags TEXT[],
        view_count BIGINT,
        like_count BIGINT,
        dislike_count BIGINT,
        favorite_count BIGINT,
        comment_count BIGINT,
        thumbnail_url TEXT,
        comments_disabled BOOLEAN,
        ratings_disabled BOOLEAN,
        description TEXT,
        region_code VARCHAR(10) NOT NULL,
        duration TEXT,
        definition TEXT,
        caption BOOLEAN,
        licensed_content BOOLEAN,
        like_view_ratio FLOAT,
        comment_view_ratio FLOAT,
        etl_timestamp TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
        last_updated TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
        PRIMARY KEY (video_id, region_code)
    );
    """)
    
    # Create etl_logs table
    db.execute_query("""
    CREATE TABLE IF NOT EXISTS etl_logs (
        id SERIAL PRIMARY KEY,
        process_name VARCHAR(100) NOT NULL,
        status VARCHAR(20) NOT NULL,
        records_processed INTEGER DEFAULT 0,
        start_time TIMESTAMP WITH TIME ZONE NOT NULL,
        end_time TIMESTAMP WITH TIME ZONE,
        error_message TEXT,
        created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
    );
    """)
