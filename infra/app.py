"""CDK app.  Reads ALERT_EMAIL from the environment or .env."""

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "infra")]

import aws_cdk as cdk  # noqa: E402
from stack import PROJECT, PostGeneratorStack  # noqa: E402

from core.env import load_env_file  # noqa: E402

load_env_file(ROOT / ".env")
limit = os.environ.get("MAX_CONCURRENCY", "none")

app = cdk.App()
PostGeneratorStack(
    app,
    PROJECT,
    alert_email=os.environ["ALERT_EMAIL"],
    # Reserving needs a higher account limit than 50. Then set MAX_CONCURRENCY.
    max_concurrency=None if limit == "none" else int(limit),
    env=cdk.Environment(
        account=os.environ.get("CDK_DEFAULT_ACCOUNT"), region="us-east-2"
    ),
)
cdk.Tags.of(app).add("project", PROJECT)
app.synth()
