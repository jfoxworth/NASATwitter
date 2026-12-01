"""The local MCP server.  Usage: python -m server.app"""

import os
import sys

from mcp.server import MCPServer

from core.env import load_env_file
from server.tools import register_tools

# Local only until the endpoint has protection of its own.
HOST = "127.0.0.1"
PORT = 8000


def build_server(**dependencies) -> MCPServer:
    server = MCPServer("nasa-post-generator")
    register_tools(server, **dependencies)
    return server


def main() -> int:
    load_env_file()
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("Error: ANTHROPIC_API_KEY is not set. Add it to .env.", file=sys.stderr)
        return 1
    build_server().run(
        "streamable-http", host=HOST, port=PORT, stateless_http=True
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
