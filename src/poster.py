# poster.py - posting implementation
"""
Functions to post content to a Facebook Page using the Graph API.
Handles simple error handling and returns the created post ID when successful.
"""
import logging
from typing import Dict, Optional

import requests

BASE_URL = "https://graph.facebook.com/v17.0"


def post_to_page(message: str, page_access_token: str, page_id: Optional[str] = None) -> Dict:
    """Post a message to the Page's feed.

    Args:
        message: The message text to post.
        page_access_token: Page access token with publish permissions.
        page_id: Optional explicit page id. If omitted, message must be posted to /me/feed with a page token.

    Returns:
        Dict: parsed JSON response from Graph API (may contain 'id' on success).
    """
    if not page_access_token:
        raise ValueError("page_access_token is required to post to Page")

    target = f"{BASE_URL}/{page_id}/feed" if page_id else f"{BASE_URL}/me/feed"
    payload = {"message": message, "access_token": page_access_token}

    try:
        resp = requests.post(target, data=payload, timeout=10)
    except requests.RequestException as exc:
        logging.exception("Network error while posting to page: %s", exc)
        return {"error": str(exc)}

    try:
        result = resp.json()
    except ValueError:
        logging.warning("Non-JSON response when posting: %s", resp.text)
        return {"error": "non-json-response", "status_code": resp.status_code, "body": resp.text}

    if resp.status_code >= 400:
        logging.warning("Graph API returned error posting to Page: %s", result)

    return result
