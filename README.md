# NASA post generator

A remote MCP server that writes X posts about space news. It never posts to X:
it returns text, and a person posts it.

**Status:** milestone 2 of 9. The MCP server runs locally, with one tool,
`create_post`. It is not deployed yet.

## How a news post is written

1. Read one source's RSS feed (`core/sources.yaml`) and take the newest item.
2. Download the page and extract the article text. If that fails, use the feed
   summary and mark the result `text_source: "feed_summary"`.
3. Ask Claude Haiku for a post and two alternatives in the requested tone.
4. Reject drafts that are too long (counted as X counts) or contain a web
   address, retry up to three times, and append the real link in code.

## Setup

```sh
python3.13 -m venv .venv
.venv/bin/pip install -e '.[dev]'
cp .env.example .env    # add your Anthropic API key
.venv/bin/pytest
.venv/bin/python -m scripts.make_post --tone snarky
```

`--dry-run` shows the chosen article without calling the model (no key needed).
`--source "SpaceNews"` picks a source.

## Running the server

```sh
.venv/bin/python -m server.app    # http://127.0.0.1:8000/mcp, Ctrl+C to stop
```

It only accepts connections from this computer. To try it by hand, run
`npx @modelcontextprotocol/inspector` (needs Node 22 or newer), choose
Streamable HTTP and enter the address above. Calling `create_post` uses your
API key.

## Adding a source

Add a `name` and `feed` URL to `core/sources.yaml`.
