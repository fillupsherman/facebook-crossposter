# fetcher.py - Graph API fetching implementation
"""
Functions to fetch recent posts from Facebook Pages using the Graph API.
Provides simple paging, retry/backoff, and a helper to fetch multiple pages.
"""
import time
import logging
from typing import List, Dict, Optional, Any

import requests

BASE_URL = "https://graph.facebook.com/v17.0"
DEFAULT_FIELDS = "message,story,created_time,id,from,attachments,permalink_url"


def fetch_recent_posts(page_id: str, token: str, since: Optional[int] = None, limit: int = 25, max_pages: int = 5) -> List[Dict[str, Any]]:
    """Fetch recent posts from a Facebook Page using the Graph API.

    Args:
        page_id: Facebook Page ID to query (string).
        token: Access token (Page or App token with the required permissions).
        since: Unix timestamp or datetime (optional) to fetch posts since that time.
        limit: number of items to request per Graph API call.
        max_pages: maximum number of paginated pages to follow.

    Returns:
        List of post objects (dicts) returned by the Graph API.
    """
    if not token:
        raise ValueError("An access token is required to fetch posts")

    posts: List[Dict[str, Any]] = []
    url = f"{BASE_URL}/{page_id}/posts"
    params: Dict[str, Any] = {
        "access_token": token,
        "fields": DEFAULT_FIELDS,
        "limit": limit,
    }

    if since is not None:
        # Accept an int timestamp or a datetime object
        try:
            import datetime as _dt

            if isinstance(since, _dt.datetime):
                params["since"] = int(since.timestamp())
            else:
                params["since"] = int(since)
        except Exception:
            params["since"] = since

    pages = 0
    backoff = 1

    while url and pages < max_pages:
        try:
            resp = requests.get(url, params=params, timeout=10)
        except requests.RequestException as exc:
            logging.exception("Network error while fetching posts for %s: %s", page_id, exc)
            time.sleep(backoff)
            backoff = min(backoff * 2, 60)
            continue

        if resp.status_code != 200:
            # Try to parse error JSON if present
            try:
                err_json = resp.json()
            except ValueError:
                logging.warning(
                    "Graph API returned status %s and non-JSON body: %s", resp.status_code, resp.text
                )
                break

            err = err_json.get("error", {})
            logging.warning("Graph API error when fetching posts for %s: %s", page_id, err)
            code = resp.status_code
            # Retry on rate limits or server errors
            if code in (429, 500, 502, 503, 504):
                time.sleep(backoff)
                backoff = min(backoff * 2, 60)
                continue
            break

        data = resp.json()
        batch = data.get("data", [])
        posts.extend(batch)

        paging = data.get("paging", {})
        next_url = paging.get("next")
        if not next_url:
            break

        # Graph's next contains the full URL, so use it and clear params
        url = next_url
        params = None
        pages += 1
        # small polite pause between page requests
        time.sleep(0.2)

    return posts


def fetch_posts_for_pages(page_ids: List[str], token: str, since: Optional[int] = None, limit: int = 25, max_pages: int = 3) -> Dict[str, List[Dict[str, Any]]]:
    """Fetch recent posts for a list of pages.

    Returns a dict mapping page_id -> list(posts). Logs errors per-page and continues.
    """
    results: Dict[str, List[Dict[str, Any]]] = {}
    for pid in page_ids:
        try:
            results[pid] = fetch_recent_posts(pid, token, since=since, limit=limit, max_pages=max_pages)
        except Exception as exc:
            logging.exception("Failed to fetch posts for %s: %s", pid, exc)
            results[pid] = []
    return results
