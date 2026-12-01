"""The server as it runs on AWS Lambda, behind the Lambda Web Adapter."""

import os

import uvicorn
from mcp.server.transport_security import TransportSecuritySettings
from starlette.applications import Starlette

from server.app import build_server


def read_secret(name: str) -> str:
    import boto3  # provided by the Lambda runtime

    response = boto3.client("ssm").get_parameter(Name=name, WithDecryption=True)
    return response["Parameter"]["Value"]


def build_web_app(**dependencies) -> Starlette:
    return build_server(**dependencies).streamable_http_app(
        streamable_http_path="/mcp",
        stateless_http=True,
        json_response=True,
        # This check guards servers on a personal computer. Here API Gateway
        # does the protecting: it checks sign-in before the server runs.
        transport_security=TransportSecuritySettings(
            enable_dns_rebinding_protection=False
        ),
    )


def main() -> None:
    os.environ["ANTHROPIC_API_KEY"] = read_secret(os.environ["API_KEY_PARAMETER"])
    uvicorn.run(build_web_app(), host="127.0.0.1", port=8080)


if __name__ == "__main__":
    main()
