"""state.py - simple JSON-backed state helpers

Stores a small JSON file at the project root (state.json) with the keys:
 - posted_ids: list of post ids that have been seen/processed
 - last_run: epoch seconds of the last run

Keepers: simple, robust, with basic error handling.
"""
import json
import logging
from pathlib import Path
from typing import Dict, Any, Optional

ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / 'state.json'


def load_state(path: Optional[Path] = None) -> Dict[str, Any]:
    """Load state from JSON file. Returns default structure if file missing or invalid."""
    p = Path(path) if path else STATE_PATH
    if not p.exists():
        return {'posted_ids': [], 'last_run': None}
    try:
        with open(p, 'r', encoding='utf-8') as fh:
            data = json.load(fh)
        # Normalize
        posted = data.get('posted_ids') or []
        if not isinstance(posted, list):
            posted = list(posted)
        last = data.get('last_run')
        return {'posted_ids': posted, 'last_run': last}
    except Exception:
        logging.exception('Failed to read state file %s; returning default state', p)
        return {'posted_ids': [], 'last_run': None}


def save_state(state: Dict[str, Any], path: Optional[Path] = None) -> None:
    """Save state to JSON file atomically (write-temp + rename where possible)."""
    p = Path(path) if path else STATE_PATH
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_suffix('.json.tmp')
        with open(tmp, 'w', encoding='utf-8') as fh:
            json.dump({'posted_ids': list(state.get('posted_ids', [])), 'last_run': state.get('last_run')}, fh, indent=2)
        # rename/replace
        tmp.replace(p)
    except Exception:
        logging.exception('Failed to save state to %s', p)
