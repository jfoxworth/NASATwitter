"""The whole news flow: choose a source, read an article, write a post."""

import anthropic
import httpx

from core.article import read_article
from core.fetch import fetch_items
from core.generate import generate_post
from core.models import Article, Item, PostResult
from core.sources import choose_source, load_sources


def pick_article(
    http: httpx.Client, source_name: str | None = None
) -> tuple[Item, Article]:
    """Return the newest item from one source, with its text.

    Used items are not skipped yet: that needs the post history store.
    """
    source = choose_source(load_sources(), source_name)
    item = fetch_items(source, http)[0]
    return item, read_article(item, http)


def create_news_post(
    tone: str,
    http: httpx.Client,
    client: anthropic.Anthropic,
    source_name: str | None = None,
) -> PostResult:
    item, article = pick_article(http, source_name)
    return generate_post(item, article, tone, client)
