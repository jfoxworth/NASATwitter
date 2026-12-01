import ast
from pathlib import Path

from conftest import FakeClient, http_returning, reply

from core.pipeline import create_news_post
from core.sources import load_sources

ROOT = Path(__file__).parent.parent


def test_feed_to_post():
    feed_url = next(s.feed for s in load_sources() if s.name == "NASA")
    http = http_returning(
        {
            feed_url: (ROOT / "tests/fixtures/feed.xml").read_bytes(),
            "https://example.com/newer": (
                ROOT / "tests/fixtures/article.html"
            ).read_bytes(),
        }
    )
    result = create_news_post("calm", http, FakeClient(reply("Done.")), "NASA")
    assert result.link == "https://example.com/newer"
    assert result.source == "NASA"


def test_core_does_not_import_mcp():
    for path in (ROOT / "core").glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, ast.Import):
                names = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom):
                names = [node.module or ""]
            else:
                continue
            assert not any(n.split(".")[0] in ("mcp", "server") for n in names), path
