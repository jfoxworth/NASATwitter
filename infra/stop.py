"""Switch the server off. Runs when the budget is exceeded."""

import os

import boto3


def handler(event, context):
    # Zero concurrency refuses every request to this one function.
    boto3.client("lambda").put_function_concurrency(
        FunctionName=os.environ["TARGET_FUNCTION"],
        ReservedConcurrentExecutions=0,
    )
