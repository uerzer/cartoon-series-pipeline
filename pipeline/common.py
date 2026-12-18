"""Shared helpers for the pipeline scripts.

All paths in config.yaml are relative to the repository root (the directory
that contains pipeline/). Nothing is resolved against the current working
directory, so scripts behave the same no matter where they are launched from.
"""

import sys
from pathlib import Path

PIPELINE_DIR = Path(__file__).resolve().parent
REPO_ROOT = PIPELINE_DIR.parent
CONFIG_PATH = PIPELINE_DIR / "config.yaml"


def load_config(path: Path = CONFIG_PATH) -> dict:
    try:
        import yaml
    except ImportError:
        sys.exit("PyYAML is missing. Install it with: pip install -r pipeline/requirements.txt")
    with open(path, encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


def resolve_repo_path(value) -> Path:
    """Resolve a path from the manifest or config against the repo root."""
    path = Path(value)
    if path.is_absolute():
        return path.resolve()
    return (REPO_ROOT / path).resolve()


def display_path(path) -> str:
    """Repo-root-relative POSIX path when inside the repo, else absolute POSIX."""
    path = Path(path).resolve()
    try:
        return path.relative_to(REPO_ROOT).as_posix()
    except ValueError:
        return path.as_posix()
