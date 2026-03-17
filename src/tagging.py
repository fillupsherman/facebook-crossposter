"""
tagging.py

Simple hashtag generator and mention mapper.

Functions:
- generate_hashtags(keywords, max_hashtags=5): create hashtag strings from keywords.
- map_mentions(text, mention_map): find names in text and return text with @-style mentions and a list of mapped IDs.
- enrich_post_text(text, keywords, mention_map, max_hashtags=5): produce enriched text and mention ids.

Note: Real Facebook Graph API tagging requires message_tags or tagging parameters; this module returns IDs to be used with the poster where supported.
"""
import re
from typing import Dict, List, Tuple


def _slugify_keyword(k: str) -> str:
    # Remove non-word characters and join words
    parts = re.findall(r"\w+", k)
    if not parts:
        return ""
    return "".join(parts).lower()


def generate_hashtags(keywords: List[str], max_hashtags: int = 5) -> List[str]:
    """Generate a list of hashtags from provided keywords.

    Simple deterministic algorithm: slugify each keyword and prefix with '#'.
    Preserves order and limits to max_hashtags unique results.
    """
    seen = set()
    tags = []
    for k in keywords:
        s = _slugify_keyword(k)
        if not s:
            continue
        tag = f"#{s}"
        if tag in seen:
            continue
        seen.add(tag)
        tags.append(tag)
        if len(tags) >= max_hashtags:
            break
    return tags


def map_mentions(text: str, mention_map: Dict[str, str]) -> Tuple[str, List[str]]:
    """Map human names/company names in `text` to mentions and return mentioned IDs.

    Args:
        text: original post text
        mention_map: mapping of canonical name -> page_id (or id string)

    Returns:
        (text_with_mentions, mentioned_ids)

    Behavior:
        - Performs case-insensitive search for each name (word-boundary aware), replaces first occurrence with '@Name' (keeps the original casing for readability)
        - Returns list of mapped ids in the order they were found (unique)

    Note: Facebook requires special tagging approaches via the Graph API; this helper provides the text and ids to be used by higher-level poster logic.
    """
    if not mention_map:
        return text, []

    mentioned_ids: List[str] = []
    out_text = text

    # Sort mention candidates by length desc to match longer names first
    candidates = sorted(mention_map.keys(), key=lambda s: len(s), reverse=True)

    for name in candidates:
        pid = mention_map.get(name)
        if not pid:
            continue
        # regex: word boundary before and after, case-insensitive
        pattern = re.compile(r"(?i)\b" + re.escape(name) + r"\b")
        match = pattern.search(out_text)
        if match:
            # preserve original matched casing
            matched_text = out_text[match.start(): match.end()]
            mention_text = f"@{matched_text}"
            out_text = out_text[: match.start()] + mention_text + out_text[match.end():]
            if pid not in mentioned_ids:
                mentioned_ids.append(pid)
    return out_text, mentioned_ids


def enrich_post_text(text: str, keywords: List[str], mention_map: Dict[str, str], max_hashtags: int = 5) -> Dict:
    """Return an enriched post payload.

    Output dict contains:
      - text: the text with inline @username-like mentions inserted
      - hashtags: list of hashtags to append
      - mention_ids: list of page/user ids found (for Graph API tagging)
    """
    t_with_mentions, mention_ids = map_mentions(text, mention_map or {})
    hashtags = generate_hashtags(keywords or [], max_hashtags=max_hashtags)
    # Append hashtags at end if not already present
    if hashtags:
        sep = "\n\n" if "\n" in t_with_mentions else " "
        # ensure hashtags not already present in text (case-insensitive)
        present = set(re.findall(r"#(\w+)", t_with_mentions, flags=re.I))
        tags_to_add = [h for h in hashtags if h.lstrip('#').lower() not in {p.lower() for p in present}]
        if tags_to_add:
            t_with_mentions = t_with_mentions + sep + " ".join(tags_to_add)

    return {"text": t_with_mentions, "hashtags": hashtags, "mention_ids": mention_ids}


# Simple CLI test when executed directly
if __name__ == '__main__':
    sample = "Great talk today by Jane Doe about AI and data"
    mentions = {"Jane Doe": "1234567890", "AI Institute": "987654"}
    kws = ["AI", "data", "machine learning"]
    print(enrich_post_text(sample, kws, mentions))
