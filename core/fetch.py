"""Reading RSS/Atom feeds."""

import calendar
import html
import re
from datetime import datetime, timezone

import feedparser
import httpx

from core import config
from core.errors import SourceError
from core.models import Item, Source


def make_http_client(**kwargs) -> httpx.Client:
    return httpx.Client(
        follow_redirects=True,
        timeout=config.HTTP_TIMEOUT_SECONDS,
        headers={"User-Agent": config.USER_AGENT},
        **kwargs,
    )


def _plain_text(markup: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", markup)).split())


def _published(entry) -> datetime | None:
    parsed = entry.get("published_parsed") or entry.get("updated_parsed")
    if parsed is None:
        return None
    return datetime.fromtimestamp(calendar.timegm(parsed), tz=timezone.utc)


def fetch_items(source: Source, http: httpx.Client) -> list[Item]:
    """Return the feed's items, newest first."""
    try:
        response = http.get(source.feed)
        response.raise_for_status()
    except httpx.HTTPError as error:
        raise SourceError(f"Could not read the {source.name} feed: {error}") from error

    items = []
    for entry in feedparser.parse(response.content).entries:
        title = _plain_text(entry.get("title", ""))
        link = entry.get("link", "")
        if not title or not link.startswith(("https://", "http://")):
            continue
        items.append(
            Item(
                title=title,
                link=link,
                summary=_plain_text(entry.get("summary", "")),
                source=source.name,
                published=_published(entry),
            )
        )
    if not items:
        raise SourceError(f"The {source.name} feed has no usable items.")

    oldest = datetime.min.replace(tzinfo=timezone.utc)
    return sorted(items, key=lambda item: item.published or oldest, reverse=True)
