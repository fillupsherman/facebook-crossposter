from pathlib import Path
from typing import Any, Dict, Iterable, Optional

import yaml

ROOT = Path(__file__).resolve().parents[1]
CONFIG_DIR = ROOT / "config"
CONFIG_CANDIDATES = (
    CONFIG_DIR / "config.local.yaml",
    CONFIG_DIR / "config.yaml",
    CONFIG_DIR / "config.example.yaml",
)


def iter_config_candidates() -> Iterable[Path]:
    return CONFIG_CANDIDATES


def get_config_path() -> Path:
    for path in iter_config_candidates():
        if path.exists():
            return path
    raise FileNotFoundError(
        "No config file found. Copy config\\config.example.yaml to "
        "config\\config.local.yaml and fill in your credentials."
    )


def load_config(path: Optional[Path] = None) -> Dict[str, Any]:
    cfg_path = Path(path) if path else get_config_path()
    with open(cfg_path, "r", encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}
