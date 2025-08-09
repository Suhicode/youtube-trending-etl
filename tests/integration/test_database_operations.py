"""
Integration tests for database operations.
"""
import pytest
import pandas as pd
from unittest.mock import patch, MagicMock
from datetime import datetime, timezone

# Import the database operations to test
from scripts.load import create_database_engine, load_data_to_db, test_connection

# Sample data for testing
SAMPLE_DATA = pd.DataFrame([
    {
        'video_id': 'test1',
        'title': 'Test Video 1',
        'channel_id': 'ch1',
        'channel_title': 'Test Channel 1',
        'view_count': 1000,
        'region_code': 'US',
        'publish_time': datetime.now(timezone.utc),
        'trending_date': datetime.now(timezone.utc)
    },
    {
        'video_id': 'test2',
        'title': 'Test Video 2',
        'channel_id': 'ch2',
        'channel_title': 'Test Channel 2',
        'view_count': 2000,
        'region_code': 'US',
        'publish_time': datetime.now(timezone.utc),
        'trending_date': datetime.now(timezone.utc)
    }
])

class TestDatabaseOperations:
    """Integration tests for database operations."""

    @patch('scripts.load.create_engine')
    def test_create_database_engine(self, mock_create_engine, test_config):
        """Test database engine creation with test config."""
        # Setup mock
        mock_engine = MagicMock()
        mock_create_engine.return_value = mock_engine
        
        # Call the function
        engine = create_database_engine(test_config['database'])
        
        # Verify the result
        assert engine is not None
        mock_create_engine.assert_called_once()
        
        # Verify connection string
        conn_str = mock_create_engine.call_args[0][0]
        assert f"{test_config['database']['name']}" in conn_str
        assert f"{test_config['database']['user']}" in conn_str
        assert f"{test_config['database']['host']}" in conn_str
        assert str(test_config['database']['port']) in conn_str

    @patch('scripts.load.pd')
    @patch('scripts.load.create_engine')
    def test_load_data_to_db(self, mock_create_engine, mock_pd, test_config):
        """Test loading data to the database."""
        # Setup mocks
        mock_engine = MagicMock()
        mock_create_engine.return_value = mock_engine
        
        # Mock pandas to_sql
        mock_df = MagicMock()
        mock_pd.DataFrame.return_value = mock_df
        
        # Call the function
        result = load_data_to_db(
            SAMPLE_DATA,
            test_config['database'],
            table_name='test_table'
        )
        
        # Verify the result and calls
        assert result is True
        mock_df.to_sql.assert_called_once_with(
            name='test_table',
            con=mock_engine,
            if_exists='append',
            index=False,
            method='multi',
            chunksize=1000
        )

    @patch('scripts.load.create_engine')
    def test_test_connection_success(self, mock_create_engine, test_config):
        """Test successful database connection."""
        # Setup mock
        mock_engine = MagicMock()
        mock_conn = MagicMock()
        mock_result = MagicMock()
        
        mock_create_engine.return_value = mock_engine
        mock_engine.connect.return_value.__enter__.return_value = mock_conn
        mock_conn.execute.return_value = mock_result
        mock_result.scalar.return_value = 1
        
        # Test the connection
        result = test_connection(test_config['database'])
        
        # Verify the result
        assert result is True
        mock_conn.execute.assert_called_once()
        
        # Verify the SQL query
        sql_call = mock_conn.execute.call_args[0][0].text
        assert 'SELECT 1' in sql_call

    @patch('scripts.load.create_engine')
    def test_test_connection_failure(self, mock_create_engine, test_config):
        """Test failed database connection."""
        # Setup mock to raise an exception
        mock_engine = MagicMock()
        mock_create_engine.return_value = mock_engine
        mock_engine.connect.side_effect = Exception("Connection failed")
        
        # Test the connection
        result = test_connection(test_config['database'])
        
        # Verify the result
        assert result is False
