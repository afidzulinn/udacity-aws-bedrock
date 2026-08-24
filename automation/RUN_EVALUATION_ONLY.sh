#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
echo "=== Udacity Bedrock EVALUATION ONLY ==="
if [[ ! -f output_eval_dataset.jsonl ]]; then
  echo "[ERROR] output_eval_dataset.jsonl missing"; exit 1
fi
VENV=".udacity_eval_only_venv"
[[ -x "$VENV/bin/python" ]] || python3 -m venv "$VENV"
"$VENV/bin/python" -m pip install --quiet --upgrade pip boto3 botocore
"$VENV/bin/python" automation/evaluation_only.py
