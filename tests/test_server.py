import asyncio
from pathlib import Path

from conftest import FakeClient, http_returning, reply
from mcp import Client

from core.sources import load_sources
from server.app import build_server

FIXTURES = Path(__file__).parent / "fixtures"


def fake_server():
    feed_url = next(s.feed for s in load_sources() if s.name == "NASA")
    routes = {
        feed_url: (FIXTURES / "feed.xml").read_bytes(),
        "https://example.com/newer": (FIXTURES / "article.html").read_bytes(),
    }
    return build_server(
        make_http=lambda: http_returning(routes),
        make_client=lambda: FakeClient(reply("Done.")),
    )


def run(action):
    async def session():
        async with Client(fake_server()) as client:
            return await action(client)

    return asyncio.run(session())


def test_create_post_is_listed_with_an_output_schema():
    (tool,) = run(lambda client: client.list_tools()).tools
    assert tool.name == "create_post"
    assert "text_source" in tool.output_schema["properties"]


def test_create_post_returns_structured_result():
    result = run(
        lambda client: client.call_tool(
            "create_post", {"tone": "calm", "source": "NASA"}
        )
    )
    assert not result.is_error
    assert result.structured_content["link"] == "https://example.com/newer"
    assert result.structured_content["tone"] == "calm"


def test_unknown_source_gives_a_readable_error():
    result = run(lambda client: client.call_tool("create_post", {"source": "Nope"}))
    assert result.is_error
    assert "Known sources" in result.content[0].text
