import logging
from typing import Dict, List, Any, Optional
from datetime import datetime
import pandas as pd

# Configure logging
logger = logging.getLogger(__name__)

def safe_int(value: Any, default: int = 0) -> int:
    """Safely convert value to integer with error handling."""
    if value is None:
        return default
    try:
        return int(value)
    except (ValueError, TypeError):
        logger.warning(f"Could not convert {value} to int, using default {default}")
        return default

def safe_float(value: Any, default: float = 0.0) -> float:
    """Safely convert value to float with error handling."""
    if value is None:
        return default
    try:
        return float(value)
    except (ValueError, TypeError):
        logger.warning(f"Could not convert {value} to float, using default {default}")
        return default

def calculate_like_view_ratio(like_count: int, view_count: int) -> float:
    """Calculate like to view ratio with safety checks."""
    if view_count <= 0:
        return 0.0
    return round(like_count / view_count, 4)

def validate_video_item(item: Dict[str, Any]) -> bool:
    """Validate if a video item has all required fields."""
    required_fields = ['id', 'snippet', 'statistics']
    for field in required_fields:
        if field not in item:
            logger.warning(f"Missing required field in video item: {field}")
            return False
    return True

def transform_data(raw_data: Dict[str, Any]) -> pd.DataFrame:
    """
    Transform raw YouTube API response into a structured DataFrame.
    
    Args:
        raw_data: Raw response from YouTube API
        
    Returns:
        pd.DataFrame: Transformed data with consistent schema
        
    Raises:
        ValueError: If raw_data is invalid or missing required fields
    """
    if not raw_data or 'items' not in raw_data:
        logger.error("Invalid or empty raw_data provided")
        raise ValueError("Invalid raw_data: missing 'items' key")
    
    videos = []
    skipped_count = 0
    
    for item in raw_data["items"]:
        if not validate_video_item(item):
            skipped_count += 1
            continue
            
        try:
            snippet = item["snippet"]
            stats = item["statistics"]
            
            # Extract basic info
            video_id = item["id"]
            title = snippet.get("title", "").strip()
            channel_title = snippet.get("channelTitle", "").strip()
            
            # Handle tags safely
            tags = snippet.get("tags", [])
            if not isinstance(tags, list):
                tags = []
                
            # Parse counts with safe defaults
            view_count = safe_int(stats.get("viewCount"), 0)
            like_count = safe_int(stats.get("likeCount"), 0)
            comment_count = safe_int(stats.get("commentCount"), 0)
            
            # Parse published_at with validation
            published_at = None
            try:
                published_at = pd.to_datetime(snippet.get("publishedAt"), utc=True)
            except (ValueError, TypeError) as e:
                logger.warning(f"Invalid published_at for video {video_id}: {e}")
            
            video = {
                "video_id": video_id,
                "title": title,
                "description": snippet.get("description", ""),
                "category_id": safe_int(snippet.get("categoryId")),
                "tags": tags,
                "published_at": published_at,
                "channel_id": snippet.get("channelId"),
                "channel_title": channel_title,
                "thumbnail_url": snippet.get("thumbnails", {}).get("high", {}).get("url"),
                "view_count": view_count,
                "like_count": like_count,
                "dislike_count": safe_int(stats.get("dislikeCount"), 0),
                "favorite_count": safe_int(stats.get("favoriteCount"), 0),
                "comment_count": comment_count,
                "like_view_ratio": calculate_like_view_ratio(like_count, view_count),
                "comment_view_ratio": calculate_like_view_ratio(comment_count, view_count) if view_count > 0 else 0,
                "duration": item.get("contentDetails", {}).get("duration", ""),
                "definition": item.get("contentDetails", {}).get("definition", ""),
                "caption": item.get("contentDetails", {}).get("caption", False),
                "licensed_content": item.get("contentDetails", {}).get("licensedContent", False),
                "region_code": raw_data.get("regionCode", ""),
                "etl_timestamp": pd.Timestamp.utcnow(),
                "raw_data": str(item)  # Store raw data for debugging
            }
            videos.append(video)
            
        except Exception as e:
            logger.error(f"Error processing video item {item.get('id', 'unknown')}: {str(e)}")
            skipped_count += 1
    
    if not videos:
        logger.error("No valid video data found after transformation")
        return pd.DataFrame()
    
    if skipped_count > 0:
        logger.warning(f"Skipped {skipped_count} invalid video records")
    
    logger.info(f"Successfully transformed {len(videos)} video records")
    return pd.DataFrame(videos)
