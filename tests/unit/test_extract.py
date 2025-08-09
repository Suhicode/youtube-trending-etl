"""
Unit tests for the extract module.
"""
import pytest
from unittest.mock import patch, MagicMock
from datetime import datetime, timezone

# Module to test
from scripts.extract import get_trending_videos, create_session

# Test data
SAMPLE_RESPONSE = {
    "items": [
        {
            "id": "test_video_id_1",
            "snippet": {
                "title": "Test Video 1",
                "channelId": "test_channel_1",
                "channelTitle": "Test Channel 1",
                "categoryId": "22",
                "publishedAt": "2023-01-01T12:00:00Z",
                "tags": ["test", "video"],
                "thumbnails": {
                    "default": {"url": "http://example.com/default.jpg"},
                    "medium": {"url": "http://example.com/medium.jpg"},
                    "high": {"url": "http://example.com/high.jpg"}
                },
                "description": "Test description"
            },
            "contentDetails": {
                "duration": "PT5M30S",
                "definition": "hd",
                "caption": "true",
                "licensedContent": True
            },
            "statistics": {
                "viewCount": "1000",
                "likeCount": "100",
                "dislikeCount": "5",
                "favoriteCount": "50",
                "commentCount": "25"
            },
            "status": {
                "license": "youtube",
                "embeddable": True,
                "publicStatsViewable": True
            }
        }
    ]
}

class TestExtractModule:
    """Test cases for the extract module."""

    def test_create_session(self):
        """Test that a session with retry strategy is created correctly."""
        session = create_session()
        
        assert session is not None
        assert session.adapters['https://'].max_retries.total == 3
        assert session.adapters['http://'].max_retries.total == 3
        
        retry = session.adapters['https://'].max_retries
        assert retry.backoff_factor == 1
        assert retry.status_forcelist == {429, 500, 502, 503, 504}
        assert retry.allowed_methods == {"GET"}

    @patch('scripts.extract.requests.Session')
    def test_get_trending_videos_success(self, mock_session_class, test_config):
        """Test successful API call to get trending videos."""
        # Setup mock
        mock_session = MagicMock()
        mock_response = MagicMock()
        mock_response.json.return_value = SAMPLE_RESPONSE
        mock_response.raise_for_status.return_value = None
        mock_session.get.return_value = mock_response
        mock_session_class.return_value = mock_session
        
        # Call the function
        api_key = test_config['youtube']['api_key']
        region_code = test_config['etl']['default_region_code']
        max_results = test_config['etl']['max_results_per_request']
        
        result = get_trending_videos(api_key, region_code, max_results)
        
        # Verify the result
        assert result == SAMPLE_RESPONSE
        
        # Verify the API call was made with correct parameters
        expected_url = f"{test_config['youtube']['base_url']}videos"
        expected_params = {
            'part': 'snippet,contentDetails,statistics,status',
            'chart': 'mostPopular',
            'regionCode': region_code,
            'maxResults': max_results,
            'key': api_key
        }
        mock_session.get.assert_called_once_with(
            expected_url,
            params=expected_params,
            timeout=test_config['youtube']['timeout_seconds']
        )

    @patch('scripts.extract.requests.Session')
    def test_get_trending_videos_retry(self, mock_session_class, test_config):
        """Test that the function retries on failure."""
        # Setup mock to fail twice then succeed
        mock_session = MagicMock()
        mock_response_fail = MagicMock()
        mock_response_fail.raise_for_status.side_effect = Exception("API Error")
        
        mock_response_success = MagicMock()
        mock_response_success.json.return_value = SAMPLE_RESPONSE
        mock_response_success.raise_for_status.return_value = None
        
        mock_session.get.side_effect = [
            mock_response_fail,
            mock_response_fail,
            mock_response_success
        ]
        mock_session_class.return_value = mock_session
        
        # Call the function
        api_key = test_config['youtube']['api_key']
        region_code = test_config['etl']['default_region_code']
        max_results = test_config['etl']['max_results_per_request']
        
        result = get_trending_videos(
            api_key, 
            region_code, 
            max_results,
            max_retries=2,
            retry_delay=0.1
        )
        
        # Verify the result and retries
        assert result == SAMPLE_RESPONSE
        assert mock_session.get.call_count == 3

    def test_get_trending_videos_invalid_api_key(self):
        """Test that an error is raised when API key is invalid."""
        with pytest.raises(ValueError, match="YouTube API key is required"):
            get_trending_videos("", "US", 10)

    @patch('scripts.extract.requests.Session')
    def test_get_trending_videos_api_error(self, mock_session_class, test_config):
        """Test that API errors are properly handled."""
        # Setup mock to fail all retries
        mock_session = MagicMock()
        mock_response = MagicMock()
        mock_response.raise_for_status.side_effect = Exception("API Error")
        mock_session.get.return_value = mock_response
        mock_session_class.return_value = mock_session
        
        # Call the function and expect an exception
        with pytest.raises(Exception, match="Failed to fetch trending videos after"):
            get_trending_videos(
                test_config['youtube']['api_key'],
                test_config['etl']['default_region_code'],
                test_config['etl']['max_results_per_request'],
                max_retries=2,
                retry_delay=0.1
            )
        
        # Verify the number of retries
        assert mock_session.get.call_count == 3  # Initial + 2 retries
