"""Data types passed between the parts of core."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel

TextSource = Literal["article", "feed_summary"]


class Source(BaseModel):
    name: str
    feed: str


class Item(BaseModel):
    title: str
    link: str
    summary: str = ""
    source: str
    published: datetime | None = None


class Article(BaseModel):
    text: str
    text_source: TextSource


class PostResult(BaseModel):
    post: str
    link: str | None
    char_count: int
    source: str
    type: str
    tone: str
    alternatives: list[str]
    # "feed_summary" means the article could not be read: check the post closely.
    text_source: TextSource
