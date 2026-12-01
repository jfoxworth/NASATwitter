"""The local MCP server.

python -m server.app --stdio   Claude starts it and talks to it directly
python -m server.app           listens on this computer only, for testing
"""

import os
import sys
from pathlib import Path

from mcp.server import MCPServer

from core.env import load_env_file
from server.tools import register_tools

# Local only until the endpoint has protection of its own.
HOST = "127.0.0.1"
PORT = 8000
# Found by location, because Claude may start the server from any folder.
ENV_FILE = Path(__file__).resolve().parent.parent / ".env"


def build_server(**dependencies) -> MCPServer:
    server = MCPServer("nasa-post-generator")
    register_tools(server, **dependencies)
    return server


def main() -> int:
    load_env_file(ENV_FILE)
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("Error: ANTHROPIC_API_KEY is not set. Add it to .env.", file=sys.stderr)
        return 1
    server = build_server()
    if "--stdio" in sys.argv[1:]:
        server.run("stdio")
    else:
        server.run("streamable-http", host=HOST, port=PORT, stateless_http=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
