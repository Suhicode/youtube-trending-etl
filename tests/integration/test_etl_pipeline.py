"""
Integration tests for the complete ETL pipeline.
"""
import pytest
import pandas as pd
from unittest.mock import patch, MagicMock, ANY
from datetime import datetime, timezone
import json

# Import the ETL components
from scripts.extract import get_trending_videos
from scripts.transform import transform_data
from scripts.load import load_data_to_db
from scripts.run_etl import run_etl_pipeline

# Test configuration
TEST_CONFIG = {
    "youtube": {"api_key": "test_key", "base_url": "https://test.api", "timeout_seconds": 10},
    "database": {"host": "localhost", "port": 5432, "name": "test_db", "user": "test"},
    "etl": {"region_codes": ["US"], "default_region_code": "US"}
}

# Sample API response
SAMPLE_API_RESPONSE = {
    "items": [{
        "id": "test1",
        "snippet": {
            "title": "Test", "channelId": "ch1", "channelTitle": "Channel 1",
            "publishedAt": "2023-01-01T12:00:00Z", "tags": ["test"]
        },
        "contentDetails": {"duration": "PT5M", "definition": "hd", "caption": "true"},
        "statistics": {"viewCount": "1000"},
        "status": {"privacyStatus": "public"}
    }]
}

class TestETLPipeline:
    """Integration tests for the ETL pipeline."""

    @patch('scripts.run_etl.get_trending_videos')
    @patch('scripts.run_etl.transform_data')
    @patch('scripts.run_etl.load_data_to_db')
    def test_complete_etl_pipeline(self, mock_load, mock_transform, mock_extract, tmp_path):
        """Test the complete ETL pipeline."""
        # Setup mocks
        mock_extract.return_value = SAMPLE_API_RESPONSE
        mock_transform.return_value = pd.DataFrame([{
            'video_id': 'test1', 'title': 'Test', 'view_count': 1000, 'region_code': 'US'
        }])
        mock_load.return_value = True
        
        # Create config
        config_path = tmp_path / "config.json"
        with open(config_path, 'w') as f:
            json.dump(TEST_CONFIG, f)
        
        # Run ETL
        assert run_etl_pipeline(str(config_path)) is True
        
        # Verify calls
        mock_extract.assert_called_once()
        mock_transform.assert_called_once()
        mock_load.assert_called_once()

    @patch('scripts.run_etl.get_trending_videos')
    def test_etl_pipeline_error(self, mock_extract, tmp_path):
        """Test ETL pipeline error handling."""
        mock_extract.side_effect = Exception("API Error")
        
        config_path = tmp_path / "config.json"
        with open(config_path, 'w') as f:
            json.dump(TEST_CONFIG, f)
        
        with pytest.raises(Exception, match="API Error"):
            run_etl_pipeline(str(config_path))
