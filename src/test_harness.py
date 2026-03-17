"""
Test harness / dry-run runner for the Facebook cross-poster.

Run this locally to perform a dry-run: fetch + filter + enrich without posting.
It prints results and simulates the enrichment step (hashtags/mentions) using config/config.yaml's mention_map.
"""
import logging

from config_loader import get_config_path, load_config
from state import load_state, save_state
from fetcher import fetch_posts_for_pages
from filter import is_relevant, extract_text
from tagging import enrich_post_text


def dry_run():
    logging.basicConfig(level=logging.INFO)
    cfg_path = get_config_path()
    cfg = load_config(cfg_path)
    token = cfg.get('page_access_token')
    followed = cfg.get('followed_pages') or []
    keywords = cfg.get('keywords') or []
    mention_map = cfg.get('mention_map') or {}
    top_n = int(cfg.get('top_n', 5))

    logging.info("Loaded config from %s", cfg_path)

    state = load_state()
    since = state.get('last_run')

    fetched = fetch_posts_for_pages(followed, token, since=since)
    all_posts = []
    for k, v in fetched.items():
        for p in v:
            p.setdefault('source_page', k)
            all_posts.append(p)

    print(f"Fetched {len(all_posts)} posts")

    new_candidates = []
    seen = set(state.get('posted_ids') or [])
    for p in all_posts:
        pid = p.get('id')
        if not pid or pid in seen:
            continue
        rel, score = is_relevant(p, keywords)
        if rel:
            text = extract_text(p)
            enriched = enrich_post_text(text, keywords, mention_map)
            new_candidates.append({'id': pid, 'score': score, 'text': text, 'enriched': enriched, 'source': p.get('source_page')})

    new_candidates.sort(key=lambda x: x['score'], reverse=True)
    top = new_candidates[:top_n]

    if not top:
        print('No candidates found')
    else:
        for i, c in enumerate(top, 1):
            print(f"---- Candidate {i} ----")
            print(f"id: {c['id']} score: {c['score']}")
            print("original:\n", c['text'])
            print("enriched:\n", c['enriched']['text'])
            print("hashtags:", c['enriched']['hashtags'])
            print("mention_ids:", c['enriched']['mention_ids'])

    # Do not save state in dry-run by default; user can enable later


if __name__ == '__main__':
    dry_run()
