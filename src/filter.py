# filter.py - relevance filtering implementation
"""
Simple keyword-based relevance scoring and filtering helpers.
"""
from typing import Dict, List, Tuple


def extract_text(post: Dict) -> str:
    """Extract human-readable text from a post dict."""
    parts = []
    if not post:
        return ""
    for key in ("message", "story", "name", "description"):
        v = post.get(key)
        if v:
            parts.append(v)
    # attachments may contain titles/descriptions
    atts = post.get("attachments", {}).get("data") if isinstance(post.get("attachments"), dict) else None
    if atts:
        for a in atts:
            if isinstance(a, dict):
                for k in ("title", "description", "caption"):
                    if a.get(k):
                        parts.append(a.get(k))
    return " ".join(parts).strip()


def score_post_by_keywords(post: Dict, keywords: List[str]) -> float:
    """Return a score (0.0 - 1.0) based on keyword matches.

    Simple algorithm: count unique keyword matches divided by number of keywords.
    Supports multi-word keywords. Case-insensitive.
    """
    if not keywords:
        return 0.0
    text = extract_text(post).lower()
    if not text:
        return 0.0
    matches = 0
    seen = set()
    for k in keywords:
        key = k.strip().lower()
        if not key:
            continue
        if key in text and key not in seen:
            matches += 1
            seen.add(key)
    return matches / len(keywords)


def is_relevant(post: Dict, keywords: List[str], threshold: float = 0.15) -> Tuple[bool, float]:
    """Determine if a post is relevant.

    Behavior:
      - If keywords are provided: compute keyword-based score as before.
      - If keywords are empty or all blank: use a safe fallback based on recency (7-day window)
        and, if created_time is not available, a simple text-length heuristic.

    Returns (is_relevant, score).
    """
    # If keywords provided, use keyword scoring
    if keywords and any(k.strip() for k in keywords):
        score = score_post_by_keywords(post, keywords)
        return (score >= threshold, score)

    # No keywords provided: fallback mode
    text = extract_text(post)
    score = 0.0

    created = post.get('created_time')
    if created:
        try:
            # Normalize ISO8601 Z -> +00:00 for fromisoformat
            import datetime as _dt
            s = created
            if isinstance(s, str) and s.endswith('Z'):
                s = s[:-1] + '+00:00'
            dt = _dt.datetime.fromisoformat(s)
            # compute age in days using UTC
            now = _dt.datetime.now(_dt.timezone.utc)
            if dt.tzinfo is None:
                # assume UTC if no tz provided
                dt = dt.replace(tzinfo=_dt.timezone.utc)
            age_days = (now - dt).total_seconds() / 86400.0
            # recency score: 1.0 for very recent, linearly decays to 0 at 7 days
            score = max(0.0, 1.0 - (age_days / 7.0))
        except Exception:
            # Parsing failed; fallback to text-length heuristic
            score = min(1.0, len(text) / 280.0)
    else:
        score = min(1.0, len(text) / 280.0)

    return (score >= threshold, score)
