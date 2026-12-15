"""Home directory resolution for Yearwheel data, config, and prompts.

Resolution order (first match wins):
1. Explicit ``home_dir`` argument (used by tests and ``yearwheel demo``).
2. ``YEARWHEEL_HOME`` environment variable (used by Docker / Render / custom paths).
3. Local git checkout root (when running from an editable checkout).
4. Platform user data directory (macOS Application Support, Windows APPDATA, XDG on Linux).
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

PACKAGE_ROOT = Path(__file__).resolve().parent
REPO_ROOT = PACKAGE_ROOT.parent


def _is_checkout_root(path: Path) -> bool:
    return (path / "pyproject.toml").is_file() and (path / "yearwheel").is_dir()


def _platform_data_dir() -> Path:
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "yearwheel"
    if sys.platform == "win32":
        base = os.environ.get("APPDATA") or str(Path.home() / "AppData" / "Roaming")
        return Path(base) / "yearwheel"
    xdg = os.environ.get("XDG_DATA_HOME")
    if xdg:
        return Path(xdg) / "yearwheel"
    return Path.home() / ".local" / "share" / "yearwheel"


def resolve_home(explicit: Path | str | None = None) -> Path:
    """Return the active Yearwheel home directory and ensure its data folder exists."""
    if explicit is not None:
        home = Path(explicit).expanduser().resolve()
    elif env_home := os.environ.get("YEARWHEEL_HOME", "").strip():
        home = Path(env_home).expanduser().resolve()
    elif _is_checkout_root(REPO_ROOT):
        home = REPO_ROOT
    else:
        home = _platform_data_dir()

    (home / "data").mkdir(parents=True, exist_ok=True)
    return home


def db_path_for(home: Path) -> Path:
    """Canonical SQLite database path inside ``home``."""
    return home / "data" / "yearwheel.db"
