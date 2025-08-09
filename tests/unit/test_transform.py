"""
Unit tests for the transform module.
"""
import pytest
from datetime import datetime, timezone
import pandas as pd
from pandas.testing import assert_frame_equal

# Module to test
from scripts.transform import (
    transform_data,
    safe_int,
    safe_float,
    calculate_like_view_ratio,
    validate_video_item
)

# Test data
SAMPLE_RAW_DATA = {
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
                "publicStatsViewable": True,
                "privacyStatus": "public"
            }
        },
        # Video with missing optional fields
        {
            "id": "test_video_id_2",
            "snippet": {
                "title": "Test Video 2",
                "channelId": "test_channel_2",
                "channelTitle": "Test Channel 2",
                "publishedAt": "2023-01-02T12:00:00Z",
                "thumbnails": {
                    "default": {"url": "http://example.com/default2.jpg"}
                },
                "description": ""
            },
            "contentDetails": {
                "duration": "PT10M",
                "definition": "sd",
                "caption": "false",
                "licensedContent": False
            },
            "statistics": {
                "viewCount": "500"
                # Missing likeCount, dislikeCount, etc.
            },
            "status": {
                "privacyStatus": "public"
            }
        }
    ]
}

class TestTransformModule:
    """Test cases for the transform module."""

    def test_safe_int(self):
        """Test safe conversion to integer."""
        assert safe_int("123") == 123
        assert safe_int(123) == 123
        assert safe_int("abc", 0) == 0
        assert safe_int(None, 999) == 999
        assert safe_int("", 1) == 1

    def test_safe_float(self):
        """Test safe conversion to float."""
        assert safe_float("123.45") == 123.45
        assert safe_float(123.45) == 123.45
        assert safe_float("abc", 0.0) == 0.0
        assert safe_float(None, 9.99) == 9.99
        assert safe_float("", 1.0) == 1.0

    def test_calculate_like_view_ratio(self):
        """Test calculation of like to view ratio."""
        assert calculate_like_view_ratio(100, 1000) == 0.1
        assert calculate_like_view_ratio(0, 1000) == 0.0
        assert calculate_like_view_ratio(100, 0) == 0.0
        assert calculate_like_view_ratio(-10, 100) == 0.0

    def test_validate_video_item(self):
        """Test validation of video items."""
        # Valid item
        valid_item = {
            "id": "test_id",
            "snippet": {"title": "Test"},
            "statistics": {},
            "contentDetails": {},
            "status": {}
        }
        assert validate_video_item(valid_item) is True
        
        # Missing required fields
        assert validate_video_item({}) is False
        assert validate_video_item({"id": "test"}) is False
        assert validate_video_item({"snippet": {}}) is False

    def test_transform_data(self):
        """Test transformation of raw data to DataFrame."""
        # Call the function
        region_code = "US"
        result = transform_data(SAMPLE_RAW_DATA, region_code)
        
        # Verify the result is a DataFrame with expected columns
        assert isinstance(result, pd.DataFrame)
        assert len(result) == 2
        
        # Check column names
        expected_columns = [
            'video_id', 'title', 'channel_id', 'channel_title', 'category_id',
            'trending_date', 'publish_time', 'tags', 'view_count', 'like_count',
            'dislike_count', 'favorite_count', 'comment_count', 'thumbnail_url',
            'comments_disabled', 'ratings_disabled', 'description', 'region_code',
            'duration', 'definition', 'caption', 'licensed_content',
            'like_view_ratio', 'comment_view_ratio'
        ]
        assert all(col in result.columns for col in expected_columns)
        
        # Check data types
        assert result['video_id'].dtype == 'object'
        assert result['title'].dtype == 'object'
        assert result['view_count'].dtype == 'int64'
        assert result['like_count'].dtype == 'float64'  # Can be NaN
        assert result['publish_time'].dtype == 'datetime64[ns]'
        assert result['region_code'].dtype == 'object'
        
        # Check values for the first video
        video1 = result[result['video_id'] == 'test_video_id_1'].iloc[0]
        assert video1['title'] == "Test Video 1"
        assert video1['channel_id'] == "test_channel_1"
        assert video1['view_count'] == 1000
        assert video1['like_count'] == 100
        assert video1['dislike_count'] == 5
        assert video1['favorite_count'] == 50
        assert video1['comment_count'] == 25
        assert video1['region_code'] == region_code
        assert video1['like_view_ratio'] == 0.1
        assert video1['comment_view_ratio'] == 0.025
        assert video1['caption'] is True
        assert video1['licensed_content'] is True
        assert video1['definition'] == "hd"
        
        # Check values for the second video (with missing fields)
        video2 = result[result['video_id'] == 'test_video_id_2'].iloc[0]
        assert video2['title'] == "Test Video 2"
        assert pd.isna(video2['like_count'])
        assert pd.isna(video2['dislike_count'])
        assert pd.isna(video2['favorite_count'])
        assert pd.isna(video2['comment_count'])
        assert video2['caption'] is False
        assert video2['licensed_content'] is False
        assert video2['definition'] == "sd"

    def test_transform_data_empty_input(self):
        """Test transformation with empty input."""
        # Empty items list
        empty_data = {"items": []}
        result = transform_data(empty_data, "US")
        assert isinstance(result, pd.DataFrame)
        assert len(result) == 0
        
        # None input
        result = transform_data(None, "US")
        assert isinstance(result, pd.DataFrame)
        assert len(result) == 0
        
        # Invalid input type
        result = transform_data({"invalid": "data"}, "US")
        assert isinstance(result, pd.DataFrame)
        assert len(result) == 0
