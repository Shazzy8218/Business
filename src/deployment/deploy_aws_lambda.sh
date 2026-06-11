#!/usr/bin/env bash
# =============================================================================
# MatchSMB — Deploy Pipeline to AWS Lambda
# =============================================================================
# Deploys the MatchSMB pipeline as an AWS Lambda function triggered by
# EventBridge / CloudWatch Scheduler.
#
# Prerequisites:
#   - AWS CLI configured (aws configure)
#   - Docker installed (for building the Lambda layer/deployment package)
#   - An S3 bucket for deployment artifacts
#
# Usage:
#   ./deploy_aws_lambda.sh [--stage staging|production]
#
# =============================================================================

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"

STAGE="${1:-staging}"
FUNCTION_NAME="matchsmb-pipeline-${STAGE}"
S3_BUCKET="${S3_BUCKET:-matchsmb-deployments}"
PACKAGE_DIR="/tmp/matchsmb-lambda-package"
ZIP_FILE="/tmp/matchsmb-pipeline-${STAGE}.zip"

echo "=== MatchSMB AWS Lambda Deployment (${STAGE}) ==="
echo "Project root: ${PROJECT_ROOT}"
echo "Function: ${FUNCTION_NAME}"

# Step 1: Create deployment package
echo ""
echo "--- Step 1: Creating deployment package ---"
rm -rf "${PACKAGE_DIR}"
mkdir -p "${PACKAGE_DIR}"

# Copy source code
cp -r "${PROJECT_ROOT}/src" "${PACKAGE_DIR}/src/"
cp "${PROJECT_ROOT}/requirements.txt" "${PACKAGE_DIR}/"

# Create Lambda handler entry point
cat > "${PACKAGE_DIR}/lambda_handler.py" << 'LAMBDA_EOF'
"""
AWS Lambda handler for MatchSMB pipeline.

Triggered by EventBridge/CloudWatch Events on a schedule.
"""

import json
import logging
import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from src.orchestrator import PipelineOrchestrator
from src.configs import load_environment

logger = logging.getLogger()
logger.setLevel(logging.INFO)


def lambda_handler(event, context):
    """Main Lambda entry point."""
    logger.info("MatchSMB pipeline triggered by: %s", event.get("source", "unknown"))

    # Load env vars from Lambda environment
    load_environment()

    orchestrator = PipelineOrchestrator()

    # Support running for a specific client
    client_id = event.get("client_id")
    orchestrator.run_full_pipeline(client_id=client_id)

    return {
        "statusCode": 200,
        "body": json.dumps({
            "message": "Pipeline execution complete",
            "client_id": client_id or "all",
        }),
    }
LAMBDA_EOF

# Step 2: Install dependencies into package
echo ""
echo "--- Step 2: Installing dependencies ---"
pip install -r "${PROJECT_ROOT}/requirements.txt" \
    --target "${PACKAGE_DIR}/" \
    --no-cache-dir \
    --quiet

# Step 3: Create ZIP
echo ""
echo "--- Step 3: Creating deployment ZIP ---"
cd "${PACKAGE_DIR}"
zip -r "${ZIP_FILE}" . -q
cd - > /dev/null
echo "Package size: $(du -h "${ZIP_FILE}" | cut -f1)"

# Step 4: Upload to S3
echo ""
echo "--- Step 4: Uploading to S3 ---"
ZIP_KEY="lambdas/matchsmb-pipeline-${STAGE}-$(date +%Y%m%d-%H%M%S).zip"
aws s3 cp "${ZIP_FILE}" "s3://${S3_BUCKET}/${ZIP_KEY}"

# Step 5: Update Lambda function
echo ""
echo "--- Step 5: Updating Lambda function ---"
aws lambda update-function-code \
    --function-name "${FUNCTION_NAME}" \
    --s3-bucket "${S3_BUCKET}" \
    --s3-key "${ZIP_KEY}" \
    --publish \
    --no-cli-pager

echo ""
echo "=== Deployment complete! ==="
echo "Function: ${FUNCTION_NAME}"
echo "Package: s3://${S3_BUCKET}/${ZIP_KEY}"

# Cleanup
rm -rf "${PACKAGE_DIR}" "${ZIP_FILE}"