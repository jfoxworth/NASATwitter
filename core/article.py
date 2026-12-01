"""Getting the text of an article, falling back to the feed summary."""

import httpx
import trafilatura

from core import config
from core.errors import SourceError
from core.models import Article, Item


def read_article(item: Item, http: httpx.Client) -> Article:
    text = _extract(item.link, http)
    if len(text) >= config.MIN_ARTICLE_CHARS:
        if len(text) > config.MAX_ARTICLE_CHARS:
            text = text[: config.MAX_ARTICLE_CHARS] + "\n[article truncated]"
        return Article(text=text, text_source="article")
    if item.summary:
        return Article(text=item.summary, text_source="feed_summary")
    raise SourceError(f"Could not read {item.link} and the feed has no summary.")


def _extract(url: str, http: httpx.Client) -> str:
    try:
        response = http.get(url)
        response.raise_for_status()
    except httpx.HTTPError:
        return ""
    return trafilatura.extract(response.text, url=url, include_comments=False) or ""
