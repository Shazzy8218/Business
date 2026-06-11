#!/usr/bin/env bash
# =============================================================================
# MatchSMB — Deploy Pipeline to Google Cloud Function
# =============================================================================
# Deploys the MatchSMB pipeline as a Google Cloud Function (2nd gen)
# triggered by Cloud Scheduler.
#
# Prerequisites:
#   - Google Cloud SDK installed (gcloud auth login)
#   - A GCP project with Cloud Functions API enabled
#   - Cloud Scheduler API enabled
#
# Usage:
#   ./deploy_gcp_cloud_function.sh [--stage staging|production]
#
# =============================================================================

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"

STAGE="${1:-staging}"
PROJECT_ID="${GCP_PROJECT_ID:-matchsmb}"
REGION="${GCP_REGION:-us-central1}"
FUNCTION_NAME="matchsmb-pipeline-${STAGE}"
SCHEDULER_JOB="matchsmb-pipeline-trigger-${STAGE}"
SERVICE_ACCOUNT="matchsmb-pipeline-sa@${PROJECT_ID}.iam.gserviceaccount.com"

echo "=== MatchSMB GCP Cloud Function Deployment (${STAGE}) ==="
echo "Project: ${PROJECT_ID}"
echo "Region: ${REGION}"
echo "Function: ${FUNCTION_NAME}"

# Step 1: Create staging directory with function code
echo ""
echo "--- Step 1: Creating function code ---"
STAGING_DIR="/tmp/matchsmb-gcf-${STAGE}"
rm -rf "${STAGING_DIR}"
mkdir -p "${STAGING_DIR}"

# Copy source
cp -r "${PROJECT_ROOT}/src" "${STAGING_DIR}/src/"
cp "${PROJECT_ROOT}/requirements.txt" "${STAGING_DIR}/"

# Create main.py (GCF entry point)
cat > "${STAGING_DIR}/main.py" << 'GCF_EOF'
"""
Google Cloud Function entry point for MatchSMB pipeline.
Triggered via HTTP by Cloud Scheduler.
"""

import json
import logging
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from src.orchestrator import PipelineOrchestrator
from src.configs import load_environment

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def run_pipeline(request):
    """HTTP-triggered Cloud Function entry point."""
    load_environment()

    request_json = request.get_json(silent=True) or {}

    logger.info("MatchSMB pipeline triggered")
    orchestrator = PipelineOrchestrator()

    client_id = request_json.get("client_id")
    orchestrator.run_full_pipeline(client_id=client_id)

    return json.dumps({
        "status": "ok",
        "message": "Pipeline execution complete",
        "client_id": client_id or "all",
    }), 200, {"Content-Type": "application/json"}
GCF_EOF

# Step 2: Deploy the Cloud Function
echo ""
echo "--- Step 2: Deploying Cloud Function ---"
gcloud functions deploy "${FUNCTION_NAME}" \
    --project="${PROJECT_ID}" \
    --region="${REGION}" \
    --runtime=python312 \
    --entry-point=run_pipeline \
    --trigger-http \
    --allow-unauthenticated \
    --source="${STAGING_DIR}" \
    --service-account="${SERVICE_ACCOUNT}" \
    --timeout=540 \
    --memory=512MB \
    --min-instances=0 \
    --max-instances=3 \
    --no-gen2

# Step 3: Set up Cloud Scheduler (if not exists)
echo ""
echo "--- Step 3: Setting up Cloud Scheduler ---"
FUNCTION_URI="https://${REGION}-${PROJECT_ID}.cloudfunctions.net/${FUNCTION_NAME}"
SCHEDULE="${SCHEDULE:-0 */2 * * *}"  # Every 2 hours by default

if gcloud scheduler jobs describe "${SCHEDULER_JOB}" --project="${PROJECT_ID}" --location="${REGION}" > /dev/null 2>&1; then
    echo "Scheduler job already exists, updating..."
    gcloud scheduler jobs update pubsub "${SCHEDULER_JOB}" \
        --project="${PROJECT_ID}" \
        --location="${REGION}" \
        --schedule="${SCHEDULE}" \
        --topic="${FUNCTION_NAME}-trigger" \
        --message-body='{}'
else
    echo "Creating new scheduler job..."
    gcloud scheduler jobs create pubsub "${SCHEDULER_JOB}" \
        --project="${PROJECT_ID}" \
        --location="${REGION}" \
        --schedule="${SCHEDULE}" \
        --topic="${FUNCTION_NAME}-trigger" \
        --message-body='{}'
fi

# Cleanup
rm -rf "${STAGING_DIR}"

echo ""
echo "=== Deployment complete! ==="
echo "Function URL: ${FUNCTION_URI}"
echo "Schedule: ${SCHEDULE}"