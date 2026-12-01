"""Loading and choosing news sources."""

import random
from pathlib import Path

import yaml

from core.errors import SourceError
from core.models import Source

DEFAULT_PATH = Path(__file__).with_name("sources.yaml")


def load_sources(path: Path = DEFAULT_PATH) -> list[Source]:
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    sources = [Source(**entry) for entry in data.get("sources") or []]
    if not sources:
        raise SourceError(f"No sources listed in {path.name}.")
    return sources


def choose_source(
    sources: list[Source], name: str | None = None, rng: random.Random | None = None
) -> Source:
    """Return the named source, or a random one.

    Random choice is temporary: rotation needs the post history store.
    """
    if name is None:
        return (rng or random).choice(sources)
    for source in sources:
        if source.name.casefold() == name.strip().casefold():
            return source
    known = ", ".join(source.name for source in sources)
    raise SourceError(f"Unknown source {name!r}. Known sources: {known}.")
