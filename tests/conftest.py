"""
Pytest configuration and fixtures for testing the YouTube Trending ETL pipeline.
"""
import os
import sys
import pytest
from pathlib import Path
from unittest.mock import MagicMock, patch

# Add the project root to the Python path
sys.path.insert(0, str(Path(__file__).parent.parent))

# Test configuration
TEST_DATA_DIR = Path(__file__).parent / "test_data"

# Ensure test data directory exists
os.makedirs(TEST_DATA_DIR, exist_ok=True)

@pytest.fixture(scope="session")
def test_config():
    """Return a test configuration dictionary."""
    return {
        "youtube": {
            "api_key": "test_api_key",
            "base_url": "https://www.googleapis.com/youtube/v3/",
            "api_version": "v3",
            "timeout_seconds": 10,
            "max_retries": 2,
            "retry_delay_seconds": 1
        },
        "database": {
            "host": "localhost",
            "port": 5432,
            "name": "test_youtube_trending",
            "user": "test_user",
            "password": "test_password",
            "pool": {
                "min_connections": 1,
                "max_connections": 5
            }
        },
        "etl": {
            "region_codes": ["US", "IN"],
            "default_region_code": "US",
            "max_results_per_request": 10,
            "max_results_total": 50
        }
    }

@pytest.fixture
def mock_requests():
    """Fixture for mocking requests."""
    with patch('requests.Session') as mock_session:
        yield mock_session

@pytest.fixture
def mock_psycopg2():
    """Fixture for mocking psycopg2 database connection."""
    with patch('psycopg2.connect') as mock_connect:
        mock_conn = MagicMock()
        mock_cur = MagicMock()
        mock_connect.return_value = mock_conn
        mock_conn.cursor.return_value = mock_cur
        yield mock_connect, mock_conn, mock_cur

@pytest.fixture
def sample_video_data():
    """Return sample video data for testing."""
    return {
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
                        "default": {"url": "http://example.com/default.jpg"}
                    },
                    "description": "Test description"
                },
                "contentDetails": {
                    "duration": "PT5M30S",
                    "definition": "hd",
                    "caption": "true"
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
