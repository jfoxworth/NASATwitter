"""Reading local settings from a .env file."""

import os
from pathlib import Path


def load_env_file(path: Path = Path(".env")) -> None:
    """Set variables from the file, without replacing ones already set."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        key, separator, value = line.partition("=")
        value = value.strip().strip("\"'")
        if separator and value and not key.lstrip().startswith("#"):
            os.environ.setdefault(key.strip(), value)
