from types import SimpleNamespace

import httpx
import pytest

from core.models import Article, Item


@pytest.fixture
def item():
    return Item(
        title="Probe reaches asteroid",
        link="https://example.com/news/probe",
        summary="A probe reached an asteroid.",
        source="Example",
    )


@pytest.fixture
def article():
    return Article(text="The probe arrived on Tuesday.", text_source="article")


class FakeClient:
    """Stands in for anthropic.Anthropic: returns queued replies."""

    def __init__(self, *replies):
        self.replies = list(replies)
        self.calls = []
        self.messages = SimpleNamespace(parse=self._parse)

    def _parse(self, **kwargs):
        self.calls.append(kwargs)
        return self.replies.pop(0)


def reply(post, *alternatives, stop_reason="end_turn"):
    from core.generate import Drafts

    parsed = Drafts(post=post, alternatives=list(alternatives))
    return SimpleNamespace(parsed_output=parsed, stop_reason=stop_reason)


def http_returning(routes):
    """An httpx client that serves {url: body}; other URLs return 404."""

    def handler(request):
        body = routes.get(str(request.url))
        if body is None:
            return httpx.Response(404)
        return httpx.Response(200, content=body)

    return httpx.Client(transport=httpx.MockTransport(handler))
