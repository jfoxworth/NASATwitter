"""Everything this project creates in AWS."""

from pathlib import Path

from aws_cdk import Duration, RemovalPolicy, Stack
from aws_cdk import aws_budgets as budgets
from aws_cdk import aws_iam as iam
from aws_cdk import aws_lambda as lambda_
from aws_cdk import aws_logs as logs
from aws_cdk import aws_sns as sns
from aws_cdk import aws_sns_subscriptions as subscriptions
from constructs import Construct

from access import add_access

PROJECT = "nasa-post-generator"
BUDGET_USD = 5
API_KEY_PARAMETER = f"/{PROJECT}/anthropic-api-key"
ADAPTER_LAYER = "arn:aws:lambda:{}:753240598075:layer:LambdaAdapterLayerArm64:30"

ROOT = Path(__file__).resolve().parent.parent


class PostGeneratorStack(Stack):
    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        alert_email: str,
        max_concurrency: int | None,
        **kwargs,
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        server = lambda_.Function(
            self,
            "Server",
            runtime=lambda_.Runtime.PYTHON_3_13,
            architecture=lambda_.Architecture.ARM_64,
            code=lambda_.Code.from_asset(str(ROOT / "build/lambda")),
            handler="run.sh",
            memory_size=512,
            # API Gateway stops waiting after 29 seconds.
            timeout=Duration.seconds(29),
            reserved_concurrent_executions=max_concurrency,
            layers=[
                lambda_.LayerVersion.from_layer_version_arn(
                    self, "Adapter", ADAPTER_LAYER.format(self.region)
                )
            ],
            environment={
                "AWS_LAMBDA_EXEC_WRAPPER": "/opt/bootstrap",
                "AWS_LWA_PORT": "8080",
                "AWS_LWA_READINESS_CHECK_PROTOCOL": "tcp",
                "API_KEY_PARAMETER": API_KEY_PARAMETER,
            },
            log_group=logs.LogGroup(
                self,
                "ServerLogs",
                retention=logs.RetentionDays.ONE_MONTH,
                removal_policy=RemovalPolicy.DESTROY,
            ),
        )
        # The key is stored by hand, so no secret is in this repo.
        server.add_to_role_policy(
            iam.PolicyStatement(
                actions=["ssm:GetParameter"],
                resources=[
                    self.format_arn(
                        service="ssm",
                        resource="parameter",
                        resource_name=API_KEY_PARAMETER[1:],
                    )
                ],
            )
        )
        # No function URL: the only way in is through the sign-in below.
        add_access(self, server, alert_email, self.region)

        stop = lambda_.Function(
            self,
            "Stop",
            runtime=lambda_.Runtime.PYTHON_3_13,
            code=lambda_.Code.from_inline((ROOT / "infra/stop.py").read_text()),
            handler="index.handler",
            environment={"TARGET_FUNCTION": server.function_name},
        )
        stop.add_to_role_policy(
            iam.PolicyStatement(
                actions=["lambda:PutFunctionConcurrency"],
                resources=[server.function_arn],
            )
        )

        topic = sns.Topic(self, "OverBudget")
        topic.add_subscription(subscriptions.LambdaSubscription(stop))
        topic.add_to_resource_policy(
            iam.PolicyStatement(
                actions=["sns:Publish"],
                principals=[iam.ServicePrincipal("budgets.amazonaws.com")],
                resources=[topic.topic_arn],
                # Only this account's budgets, so no one else can trigger it.
                conditions={"StringEquals": {"aws:SourceAccount": self.account}},
            )
        )

        email = budgets.CfnBudget.SubscriberProperty(
            subscription_type="EMAIL", address=alert_email
        )
        switch = budgets.CfnBudget.SubscriberProperty(
            subscription_type="SNS", address=topic.topic_arn
        )

        def alert(percent, subscribers):
            return budgets.CfnBudget.NotificationWithSubscribersProperty(
                notification=budgets.CfnBudget.NotificationProperty(
                    notification_type="ACTUAL",
                    comparison_operator="GREATER_THAN",
                    threshold=percent,
                ),
                subscribers=subscribers,
            )

        budgets.CfnBudget(
            self,
            "Budget",
            budget=budgets.CfnBudget.BudgetDataProperty(
                budget_type="COST",
                time_unit="MONTHLY",
                budget_limit=budgets.CfnBudget.SpendProperty(
                    amount=BUDGET_USD, unit="USD"
                ),
                # Counts only this project. Needs the "project" cost allocation
                # tag to be activated in the Billing console.
                cost_filters={"TagKeyValue": [f"user:project${PROJECT}"]},
            ),
            notifications_with_subscribers=[
                alert(80, [email]),
                alert(100, [email, switch]),
            ],
        )
