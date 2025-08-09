"""
Fixtures and configuration for integration tests.
"""
import pytest
import os
import json
from pathlib import Path
from unittest.mock import patch

# Add the project root to the Python path
PROJECT_ROOT = Path(__file__).parent.parent.parent
os.environ['PYTHONPATH'] = str(PROJECT_ROOT)

@pytest.fixture(scope="module")
def test_config():
    """Load test configuration."""
    config_path = PROJECT_ROOT / 'tests' / 'test_config.json'
    with open(config_path) as f:
        return json.load(f)

@pytest.fixture
def mock_youtube_api():
    """Mock YouTube API responses."""
    with patch('scripts.extract.requests.Session') as mock_session:
        mock_response = {
            "items": [
                {
                    "id": "test1",
                    "snippet": {
                        "title": "Test Video",
                        "channelId": "ch1",
                        "channelTitle": "Test Channel",
                        "publishedAt": "2023-01-01T12:00:00Z",
                        "tags": ["test"]
                    },
                    "contentDetails": {
                        "duration": "PT5M",
                        "definition": "hd",
                        "caption": "true"
                    },
                    "statistics": {
                        "viewCount": "1000"
                    },
                    "status": {
                        "privacyStatus": "public"
                    }
                }
            ]
        }
        mock_session.return_value.get.return_value.json.return_value = mock_response
        yield mock_session

@pytest.fixture
def sample_transformed_data():
    """Return sample transformed data for testing."""
    return [
        {
            'video_id': 'test1',
            'title': 'Test Video',
            'channel_id': 'ch1',
            'channel_title': 'Test Channel',
            'view_count': 1000,
            'region_code': 'US'
        }
    ]
