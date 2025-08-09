"""
Unit tests for the load module.
"""
import pytest
import pandas as pd
from unittest.mock import MagicMock, patch, ANY
from datetime import datetime, timezone
from sqlalchemy import create_engine
from sqlalchemy.engine.base import Engine

# Module to test
from scripts.load import (
    create_database_engine,
    create_table_if_not_exists,
    load_data_to_db,
    test_connection
)

# Test data
SAMPLE_DF = pd.DataFrame([
    {
        'video_id': 'test_video_1',
        'title': 'Test Video 1',
        'channel_id': 'channel_1',
        'channel_title': 'Channel 1',
        'category_id': 22,
        'trending_date': datetime(2023, 1, 1, tzinfo=timezone.utc),
        'publish_time': datetime(2023, 1, 1, 12, 0, 0, tzinfo=timezone.utc),
        'tags': ['test', 'video'],
        'view_count': 1000,
        'like_count': 100,
        'dislike_count': 5,
        'favorite_count': 50,
        'comment_count': 25,
        'thumbnail_url': 'http://example.com/thumb.jpg',
        'comments_disabled': False,
        'ratings_disabled': False,
        'description': 'Test description',
        'region_code': 'US',
        'duration': 'PT5M30S',
        'definition': 'hd',
        'caption': True,
        'licensed_content': True,
        'like_view_ratio': 0.1,
        'comment_view_ratio': 0.025
    }
])

class TestLoadModule:
    """Test cases for the load module."""

    def test_create_database_engine_success(self, test_config):
        """Test creating a database engine with valid config."""
        db_config = test_config['database']
        engine = create_database_engine(db_config)
        
        assert isinstance(engine, Engine)
        assert str(engine.url) == f"postgresql://{db_config['user']}:{db_config['password']}@{db_config['host']}:{db_config['port']}/{db_config['name']}"

    def test_create_database_engine_missing_config(self):
        """Test creating a database engine with missing config."""
        with pytest.raises(Exception):
            create_database_engine({})

    @patch('scripts.load.create_engine')
    def test_create_database_engine_error(self, mock_create_engine, test_config):
        """Test error handling when creating a database engine fails."""
        mock_create_engine.side_effect = Exception("Connection failed")
        
        with pytest.raises(Exception, match="Error creating database engine"):
            create_database_engine(test_config['database'])

    @patch('scripts.load.create_engine')
    def test_create_table_if_not_exists(self, mock_create_engine, test_config):
        """Test table creation if it doesn't exist."""
        # Setup mock
        mock_engine = MagicMock()
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        
        mock_create_engine.return_value = mock_engine
        mock_engine.connect.return_value.__enter__.return_value = mock_conn
        mock_conn.execute.return_value = mock_cursor
        
        # Call the function
        table_name = "test_table"
        result = create_table_if_not_exists(mock_conn, table_name)
        
        # Verify the result and calls
        assert result is True
        mock_conn.execute.assert_called_once()
        
        # Verify the SQL contains the table name
        sql_call = mock_conn.execute.call_args[0][0].text
        assert f'CREATE TABLE IF NOT EXISTS {table_name}' in sql_call

    @patch('scripts.load.pd')
    @patch('scripts.load.create_engine')
    def test_load_data_to_db_success(self, mock_create_engine, mock_pd, test_config):
        """Test successful data loading to the database."""
        # Setup mocks
        mock_engine = MagicMock()
        mock_create_engine.return_value = mock_engine
        
        # Mock pandas to_sql
        mock_df = MagicMock()
        mock_pd.DataFrame.return_value = mock_df
        
        # Call the function
        table_name = "youtube_videos"
        result = load_data_to_db(
            SAMPLE_DF,
            test_config['database'],
            table_name=table_name
        )
        
        # Verify the result and calls
        assert result is True
        
        # Verify pandas to_sql was called with correct parameters
        mock_df.to_sql.assert_called_once_with(
            name=table_name,
            con=mock_engine,
            if_exists='append',
            index=False,
            method='multi',
            chunksize=1000
        )

    @patch('scripts.load.pd')
    @patch('scripts.load.create_engine')
    def test_load_data_to_db_empty_df(self, mock_create_engine, mock_pd, test_config):
        """Test loading an empty DataFrame."""
        # Setup mocks
        mock_engine = MagicMock()
        mock_create_engine.return_value = mock_engine
        
        # Empty DataFrame
        mock_pd.DataFrame.return_value = pd.DataFrame()
        
        # Call the function
        result = load_data_to_db(
            pd.DataFrame(),
            test_config['database'],
            table_name="youtube_videos"
        )
        
        # Verify the result and that to_sql was not called
        assert result is False
        mock_pd.DataFrame.return_value.to_sql.assert_not_called()

    @patch('scripts.load.create_engine')
    def test_load_data_to_db_error(self, mock_create_engine, test_config):
        """Test error handling during data loading."""
        # Setup mock to raise an exception
        mock_engine = MagicMock()
        mock_create_engine.return_value = mock_engine
        
        # Mock pandas to_sql to raise an exception
        with patch('pandas.DataFrame') as mock_df_class:
            mock_df = MagicMock()
            mock_df_class.return_value = mock_df
            mock_df.to_sql.side_effect = Exception("Database error")
            
            # Call the function and expect an exception
            with pytest.raises(Exception, match="Error loading data"):
                load_data_to_db(
                    SAMPLE_DF,
                    test_config['database'],
                    table_name="youtube_videos"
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
        
        # Call the function
        result = test_connection(test_config['database'])
        
        # Verify the result and calls
        assert result is True
        mock_conn.execute.assert_called_once()
        
    @patch('scripts.load.create_engine')
    def test_test_connection_failure(self, mock_create_engine, test_config):
        """Test failed database connection."""
        # Setup mock to raise an exception
        mock_engine = MagicMock()
        mock_create_engine.return_value = mock_engine
        mock_engine.connect.side_effect = Exception("Connection failed")
        
        # Call the function and expect False
        result = test_connection(test_config['database'])
        assert result is False
