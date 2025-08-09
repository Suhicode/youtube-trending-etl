import os
import json
import logging
import time
from typing import Dict, Any, Optional

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# Configure logging
logger = logging.getLogger(__name__)

def create_session() -> requests.Session:
    """Create a requests session with retry strategy."""
    session = requests.Session()
    
    # Configure retry strategy
    retry_strategy = Retry(
        total=3,
        backoff_factor=1,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET"]
    )
    
    adapter = HTTPAdapter(max_retries=retry_strategy)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    
    return session

def get_trending_videos(api_key: str, region_code: str = "IN", max_results: int = 50) -> Dict[str, Any]:
    """
    Fetch trending videos from YouTube Data API.
    
    Args:
        api_key: YouTube Data API v3 key
        region_code: ISO 3166-1 alpha-2 country code
        max_results: Maximum number of results to return (1-50)
        
    Returns:
        Dictionary containing the API response
        
    Raises:
        ValueError: If API key is not provided
        requests.exceptions.RequestException: If the API request fails
    """
    if not api_key:
        raise ValueError("YouTube API key is required")
    
    if not (1 <= max_results <= 50):
        logger.warning("max_results must be between 1 and 50. Setting to 50.")
        max_results = 50
    
    url = "https://www.googleapis.com/youtube/v3/videos"
    params = {
        "part": "snippet,statistics,contentDetails",
        "chart": "mostPopular",
        "regionCode": region_code,
        "maxResults": max_results,
        "key": api_key
    }
    
    session = create_session()
    
    try:
        logger.info(f"Fetching trending videos for region: {region_code}")
        response = session.get(url, params=params, timeout=30)
        response.raise_for_status()
        
        data = response.json()
        
        # Check for API errors in the response
        if 'error' in data:
            error_msg = data.get('error', {}).get('message', 'Unknown API error')
            logger.error(f"YouTube API error: {error_msg}")
            raise requests.exceptions.RequestException(f"YouTube API error: {error_msg}")
        
        logger.info(f"Successfully fetched {len(data.get('items', []))} trending videos")
        return data
        
    except requests.exceptions.RequestException as e:
        logger.error(f"Error fetching trending videos: {str(e)}")
        raise
    except json.JSONDecodeError as e:
        logger.error(f"Error decoding API response: {str(e)}")
        raise requests.exceptions.RequestException("Invalid JSON response from YouTube API")
    except Exception as e:
        logger.error(f"Unexpected error in get_trending_videos: {str(e)}")
        raise
