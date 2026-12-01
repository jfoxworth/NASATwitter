import random

import pytest

from core.errors import SourceError
from core.sources import choose_source, load_sources


def test_shipped_source_list_loads():
    sources = load_sources()
    assert {"NASA", "SpaceNews", "Spaceflight Now", "Ars Technica Space"} <= {
        s.name for s in sources
    }
    assert all(s.feed.startswith("https://") for s in sources)


def test_added_source_is_picked_up(tmp_path):
    path = tmp_path / "sources.yaml"
    path.write_text("sources:\n  - name: New\n    feed: https://example.com/rss\n")
    assert [s.name for s in load_sources(path)] == ["New"]


def test_empty_list_is_an_error(tmp_path):
    path = tmp_path / "sources.yaml"
    path.write_text("sources:\n")
    with pytest.raises(SourceError):
        load_sources(path)


def test_choose_by_name_ignores_case():
    assert choose_source(load_sources(), "spacenews").name == "SpaceNews"


def test_unknown_name_lists_known_sources():
    with pytest.raises(SourceError, match="Spaceflight Now"):
        choose_source(load_sources(), "nope")


def test_no_name_picks_from_list():
    sources = load_sources()
    assert choose_source(sources, rng=random.Random(1)) in sources
