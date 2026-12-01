# NASA post generator

## Switch the deployed server off or on

```sh
scripts/server.sh off       # stop it now
scripts/server.sh on        # start it again
scripts/server.sh status
```

Needs the AWS CLI, signed in to the account it is deployed in. Off means the
server runs for no one; the gateway and sign-in stay in place.

A remote MCP server that writes X posts about space news. It never posts to X:
it returns text, and a person posts it.

**Status:** the MCP server, with one tool (`create_post`), is deployed to AWS
behind API Gateway and Cognito sign-in. Connecting from Claude is not yet
confirmed. Automatic deployment from GitHub is not set up.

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

## Deploying

Needs `ALERT_EMAIL` in `.env` and the Anthropic key in SSM Parameter Store as
`/nasa-post-generator/anthropic-api-key` (SecureString).

```sh
.venv/bin/pip install -e '.[dev,infra]'
sh scripts/build_lambda.sh
cd infra && npx aws-cdk@2 deploy
```

Do not commit the address that the deploy prints. Requests are accepted only
from Anthropic's addresses with a valid sign-in. The $5 budget shut-off works
only once the `project` cost allocation tag is activated in AWS Billing.

## Adding a source

Add a `name` and `feed` URL to `core/sources.yaml`.
