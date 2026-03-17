#!/usr/bin/env python3
"""Main runner: load config, fetch posts, filter/score, dedupe, sort, print and persist state.

This script integrates the existing fetcher and filter modules into a simple end-to-end
pipeline. It loads a JSON state file (posted_ids, last_run) to avoid re-processing the same
posts and saves updated state after a run.
"""
import logging
import yaml
import time
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any

# Local helpers
from config_loader import load_config, get_config_path
from state import load_state, save_state
from fetcher import fetch_posts_for_pages
from filter import is_relevant, score_post_by_keywords, extract_text

ROOT = Path(__file__).resolve().parents[1]


def _flatten_posts(fetched: Dict[str, List[Dict[str, Any]]]) -> List[Dict[str, Any]]:
    out = []
    for page_id, posts in fetched.items():
        for p in posts:
            p = dict(p)  # shallow copy to avoid mutating original
            p.setdefault('source_page', page_id)
            out.append(p)
    return out


def main():
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')
    try:
        cfg_path = get_config_path()
        cfg = load_config(cfg_path)
    except Exception as exc:
        logging.exception("Failed to load config: %s", exc)
        return

    logging.info("Loaded config from %s", cfg_path)

    token = cfg.get('page_access_token') or cfg.get('access_token')
    followed = cfg.get('followed_pages') or []
    keywords = cfg.get('keywords') or []
    top_n = int(cfg.get('top_n', 5))

    logging.info("Starting pipeline: %d pages configured, keywords=%s", len(followed), keywords)

    # Load persistent state (posted_ids: list[str], last_run: int)
    try:
        state = load_state()
    except Exception:
        logging.exception("Failed to load state; initializing empty state")
        state = {'posted_ids': [], 'last_run': None}

    posted_ids = set(state.get('posted_ids') or [])
    last_run = state.get('last_run')

    # Use last_run as 'since' to fetch only recent posts if available
    since = None
    if last_run:
        try:
            # stored as int epoch seconds
            since = int(last_run)
        except Exception:
            since = None

    if not followed:
        logging.warning('No followed_pages configured; exiting')
        return

    try:
        fetched = fetch_posts_for_pages(followed, token, since=since)
    except Exception:
        logging.exception('Fetching posts failed; aborting run')
        return

    all_posts = _flatten_posts(fetched)
    logging.info('Fetched %d posts in total', len(all_posts))

    # Deduplicate and filter out posts we've already seen
    unique = {}
    for p in all_posts:
        pid = p.get('id')
        if not pid:
            continue
        if pid in unique:
            continue
        unique[pid] = p

    candidates = []
    for pid, p in unique.items():
        if pid in posted_ids:
            # skip posts already processed in previous runs
            continue
        try:
            relevant, score = is_relevant(p, keywords, threshold=float(cfg.get('threshold', 0.15)))
        except Exception:
            # fallback to scoring function if is_relevant has issues
            score = score_post_by_keywords(p, keywords)
            relevant = score >= float(cfg.get('threshold', 0.15))
        if relevant:
            p['_score'] = score
            candidates.append(p)

    # Sort by score desc and take top N
    candidates.sort(key=lambda x: x.get('_score', 0.0), reverse=True)
    top = candidates[:top_n]

    # Print and log top candidates
    if not top:
        logging.info('No relevant new posts found in this run.')
    else:
        logging.info('Top %d candidates:', len(top))
        for idx, p in enumerate(top, start=1):
            text = extract_text(p)
            permalink = p.get('permalink_url') or p.get('link') or ''
            score = p.get('_score', 0.0)
            out = f"#{idx} [{p.get('source_page')}] score={score:.3f} id={p.get('id')} url={permalink}\n{text}"
            print(out)
            logging.info(out)

    # Persist state: update last_run and add fetched ids to posted_ids to avoid reprocessing
    try:
        now_ts = int(time.time())
        # We choose to record all fetched ids (seen), not only posted; this avoids reprocessing
        new_seen = set(posted_ids)  # start with previous
        for p in unique.values():
            pid = p.get('id')
            if pid:
                new_seen.add(pid)
        new_state = {'posted_ids': list(new_seen), 'last_run': now_ts}
        save_state(new_state)
        logging.info('Saved state: last_run=%s total_seen=%d', now_ts, len(new_seen))
    except Exception:
        logging.exception('Failed to save state')


if __name__ == '__main__':
    main()
