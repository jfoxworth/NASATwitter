from pathlib import Path

import pytest
from conftest import http_returning

from core.article import read_article
from core.errors import SourceError
from core.fetch import fetch_items
from core.models import Source

FIXTURES = Path(__file__).parent / "fixtures"
SOURCE = Source(name="Example", feed="https://example.com/rss")


def test_items_are_newest_first_cleaned_and_filtered():
    http = http_returning({SOURCE.feed: (FIXTURES / "feed.xml").read_bytes()})
    items = fetch_items(SOURCE, http)
    assert [i.title for i in items] == ["Newer & better story", "Older story"]
    assert items[0].summary == "A new thing."


@pytest.mark.parametrize("routes", [{}, {SOURCE.feed: b"<html>not a feed</html>"}])
def test_unusable_feed_is_an_error(routes):
    with pytest.raises(SourceError):
        fetch_items(SOURCE, http_returning(routes))


def test_article_text_is_extracted(item):
    http = http_returning({item.link: (FIXTURES / "article.html").read_bytes()})
    article = read_article(item, http)
    assert article.text_source == "article"
    assert "arrived at the asteroid" in article.text
    assert "newsletter" not in article.text


def test_unreadable_article_falls_back_to_summary(item):
    article = read_article(item, http_returning({}))
    assert article.text_source == "feed_summary"
    assert article.text == item.summary


def test_no_article_and_no_summary_is_an_error(item):
    with pytest.raises(SourceError):
        read_article(item.model_copy(update={"summary": ""}), http_returning({}))
