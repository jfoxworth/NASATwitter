"""The only way in from outside: API Gateway, with sign-in in front.

Requests must come from Anthropic's network and carry a token for the one
account in the user pool. Anything else is refused before the server runs.
"""

import json

from aws_cdk import CfnOutput, Duration, Fn, RemovalPolicy
from aws_cdk import aws_apigateway as apigateway
from aws_cdk import aws_cognito as cognito
from aws_cdk import aws_iam as iam
from aws_cdk import aws_lambda as lambda_
from constructs import Construct

# https://platform.claude.com/docs/en/api/ip-addresses (outbound)
ANTHROPIC_RANGES = ["160.79.104.0/21", "153.61.208.0/20"]
CLAUDE_CALLBACK = "https://claude.ai/api/mcp/auth_callback"
STAGE = "prod"
METADATA_PATH = ".well-known/oauth-protected-resource"


def add_access(
    scope: Construct, server: lambda_.IFunction, owner_email: str, region: str
) -> None:
    pool = cognito.UserPool(
        scope,
        "Users",
        self_sign_up_enabled=False,
        sign_in_aliases=cognito.SignInAliases(email=True),
        # Off at the owner's request: sign-in is email and password.
        mfa=cognito.Mfa.OFF,
        password_policy=cognito.PasswordPolicy(min_length=14),
        account_recovery=cognito.AccountRecovery.EMAIL_ONLY,
        removal_policy=RemovalPolicy.DESTROY,
    )
    cognito.CfnUserPoolUser(
        scope,
        "Owner",
        user_pool_id=pool.user_pool_id,
        username=owner_email,
        user_attributes=[
            cognito.CfnUserPoolUser.AttributeTypeProperty(
                name="email", value=owner_email
            ),
            cognito.CfnUserPoolUser.AttributeTypeProperty(
                name="email_verified", value="true"
            ),
        ],
    )
    # A random-looking sign-in address, taken from this stack's own ID.
    stack_id = Fn.select(2, Fn.split("/", Fn.ref("AWS::StackId")))
    domain = pool.add_domain(
        "Domain",
        cognito_domain=cognito.CognitoDomainOptions(
            domain_prefix=Fn.join("", ["npg-", Fn.select(4, Fn.split("-", stack_id))])
        ),
    )
    use = cognito.ResourceServerScope(scope_name="use", scope_description="Use")
    resource = pool.add_resource_server(
        "Scopes", identifier="nasa", scopes=[use]
    )
    client = pool.add_client(
        "Claude",
        generate_secret=True,
        o_auth=cognito.OAuthSettings(
            flows=cognito.OAuthFlows(authorization_code_grant=True),
            scopes=[cognito.OAuthScope.resource_server(resource, use)],
            callback_urls=[CLAUDE_CALLBACK],
        ),
        access_token_validity=Duration.hours(1),
        refresh_token_validity=Duration.days(30),
        prevent_user_existence_errors=True,
    )

    api = apigateway.RestApi(
        scope,
        "Api",
        endpoint_types=[apigateway.EndpointType.REGIONAL],
        cloud_watch_role=False,
        deploy_options=apigateway.StageOptions(
            stage_name=STAGE, throttling_rate_limit=2, throttling_burst_limit=5
        ),
        policy=iam.PolicyDocument(
            statements=[
                iam.PolicyStatement(
                    principals=[iam.AnyPrincipal()],
                    actions=["execute-api:Invoke"],
                    resources=["execute-api:/*"],
                    conditions={"IpAddress": {"aws:SourceIp": ANTHROPIC_RANGES}},
                ),
                # An explicit refusal, so no sign-in can override the address.
                iam.PolicyStatement(
                    effect=iam.Effect.DENY,
                    principals=[iam.AnyPrincipal()],
                    actions=["execute-api:Invoke"],
                    resources=["execute-api:/*"],
                    conditions={"NotIpAddress": {"aws:SourceIp": ANTHROPIC_RANGES}},
                ),
            ]
        ),
    )
    base = f"https://{api.rest_api_id}.execute-api.{region}.amazonaws.com/{STAGE}"

    authorizer = apigateway.CognitoUserPoolsAuthorizer(
        scope, "SignIn", cognito_user_pools=[pool]
    )
    mcp = api.root.add_resource("mcp")
    for method in ("GET", "POST", "DELETE"):
        mcp.add_method(
            method,
            apigateway.LambdaIntegration(server),
            authorizer=authorizer,
            authorization_type=apigateway.AuthorizationType.COGNITO,
            authorization_scopes=["nasa/use"],
        )

    # Tells Claude where to sign in. A fixed reply: the server does not run.
    metadata = json.dumps(
        {
            "resource": f"{base}/mcp",
            "authorization_servers": [pool.user_pool_provider_url],
            "scopes_supported": ["nasa/use"],
        }
    )
    node = api.root
    for part in METADATA_PATH.split("/"):
        node = node.add_resource(part)
    node.add_method(
        "GET",
        apigateway.MockIntegration(
            request_templates={"application/json": '{"statusCode": 200}'},
            integration_responses=[
                apigateway.IntegrationResponse(
                    status_code="200",
                    response_templates={"application/json": metadata},
                )
            ],
        ),
        method_responses=[apigateway.MethodResponse(status_code="200")],
    )
    # No stage reference here, which would make resources depend on each other.
    challenge = f'Bearer resource_metadata="{base}/{METADATA_PATH}"'
    api.add_gateway_response(
        "Unauthorized",
        type=apigateway.ResponseType.UNAUTHORIZED,
        response_headers={"WWW-Authenticate": f"'{challenge}'"},
    )

    CfnOutput(scope, "ConnectorUrl", value=f"{base}/mcp")
    CfnOutput(scope, "UserPoolId", value=pool.user_pool_id)
    CfnOutput(scope, "ClientId", value=client.user_pool_client_id)
    CfnOutput(scope, "SignInDomain", value=domain.base_url())
