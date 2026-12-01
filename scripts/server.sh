#!/bin/sh
# Switch the deployed server off or on.  Usage: scripts/server.sh off|on|status
set -eu
region=us-east-2

case "${1:-}" in
  off|on|status) ;;
  *) echo "Usage: $0 off|on|status" >&2; exit 2 ;;
esac

function=$(aws cloudformation list-stack-resources --region "$region" \
  --stack-name nasa-post-generator --output text --query \
  "StackResourceSummaries[?ResourceType=='AWS::Lambda::Function' && starts_with(LogicalResourceId, 'Server')].PhysicalResourceId")
[ -n "$function" ] || { echo "Server not found in AWS." >&2; exit 1; }

case "$1" in
  off) aws lambda put-function-concurrency --region "$region" \
         --function-name "$function" --reserved-concurrent-executions 0 >/dev/null ;;
  on)  aws lambda delete-function-concurrency --region "$region" \
         --function-name "$function" ;;
esac

limit=$(aws lambda get-function-concurrency --region "$region" \
  --function-name "$function" --query ReservedConcurrentExecutions --output text)
if [ "$limit" = "0" ]; then echo "Server is OFF"; else echo "Server is ON"; fi
