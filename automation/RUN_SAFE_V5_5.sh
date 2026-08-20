#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

echo "======================================================================"
echo " Udacity Bedrock Flow + AgentCore SAFE V5.5"
echo " deterministic 3-field bug agent | runtime backup+rollback | canary Flow"
echo "======================================================================"

if [[ ! -f "online_shop_faq.md" ]]; then
  echo "[ERROR] Put automation/ inside project/starter/"
  exit 1
fi

VENV=".udacity_safe_v5_venv"

if [[ ! -x "$VENV/bin/python" ]]; then
  echo "[INFO] Creating isolated Python environment: $VENV"
  python3 -m venv "$VENV"
fi

"$VENV/bin/python" -m pip install --quiet --upgrade pip
"$VENV/bin/python" -m pip install --quiet --upgrade boto3 botocore

echo "[INFO] Starting SAFE V5.5..."
"$VENV/bin/python" automation/safe_project_v5_5.py "$@"
