"""The tools the server offers. All the work happens in core."""

from collections.abc import Callable

import anthropic
import httpx
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

from core.errors import PostError
from core.fetch import make_http_client
from core.models import PostResult
from core.pipeline import create_news_post


def register_tools(
    server: MCPServer,
    make_http: Callable[[], httpx.Client] = make_http_client,
    make_client: Callable[[], anthropic.Anthropic] = anthropic.Anthropic,
) -> None:
    @server.tool(
        # Writes nothing anywhere, but reads news sites on the open web.
        annotations=ToolAnnotations(read_only_hint=True, open_world_hint=True),
    )
    def create_post(tone: str = "informative", source: str | None = None) -> PostResult:
        """Write an X post about the latest space news. Nothing is posted to X.

        Args:
            tone: How the post should sound, for example "informative" or "snarky".
            source: Name of one news source. Leave out to pick one at random.

        If text_source in the result is "feed_summary", the full article could
        not be read, so tell the user to check the post against the link.
        """
        try:
            with make_http() as http:
                return create_news_post(tone, http, make_client(), source)
        except PostError as error:
            raise ToolError(str(error)) from error
