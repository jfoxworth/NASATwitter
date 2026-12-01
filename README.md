# NASA post generator

Ask Claude for a post about the latest space news, and get back a draft for X
with two alternatives and a link to the source article.

This is a remote [MCP](https://modelcontextprotocol.io) server written in Python
and deployed to AWS. Claude calls its `create_post` tool; the server reads a news
feed, extracts the article and uses Claude Haiku to write the post. It never
posts to X: a person checks the text and posts it.

**What it demonstrates**

- **An MCP server** with structured output, usable remotely or on one machine.
- **Locked-down access:** API Gateway accepts requests only from Anthropic's
  published addresses, and tool calls also need a Cognito sign-in.
- **Cost controls:** gateway rate limits, a $5 monthly budget that switches the
  server off, and a script to switch it off by hand.
- **Infrastructure as code** with AWS CDK in Python (Lambda, API Gateway,
  Cognito, Budgets, SNS).
- **Guardrails on model output:** length counted as X counts it, no web
  addresses from the model, retries, and article text treated as untrusted.
- **Tests** that run without network access or API calls.

```
Claude -> API Gateway (address check, sign-in) -> Lambda (MCP server)
                                                    |-> news feeds and articles
                                                    |-> Anthropic API
```

**Status:** news posts work, and Claude can connect to the deployed server. Not
built yet: post history, other post types (including pictures), quality
evaluations and automatic deployment from GitHub.

## Getting a post from Claude

This needs the server deployed (see Deploying) and added to Claude as a custom
connector, using your own OAuth client from the Cognito user pool. Then ask in a
normal chat:

> Use nasa-post-generator to write a post about the latest space news.

You can name a tone, a source or both:

> Use nasa-post-generator to write a snarky post from Universe Today.

The tone defaults to informative, and the source is picked at random from
`core/sources.yaml`. The tool returns the post, alternatives, article link and
character count. If `text_source` is `feed_summary`, the full article could not
be read, so check the post against the link. Each request uses the server's
Anthropic key.

## Switch the deployed server off or on

```sh
scripts/server.sh off       # stop it now
scripts/server.sh on        # start it again
scripts/server.sh status
```

Needs the AWS CLI, signed in to the account it is deployed in. Off means the
server runs for no one; the gateway and sign-in stay in place.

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
