#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export GIT_PAGER=cat PAGER=cat
REPO="https://github.com/afidzulinn/udacity-aws-bedrock.git"

required=(
 "evidence/02-classifier-prompt.png"
 "evidence/03-condition-expressions.png"
 "evidence/12-evaluation-results.png"
 "evidence/18_evaluation_summary.json"
 "README_SUBMISSION.md"
)
missing=0
for f in "${required[@]}"; do
  [[ -f "$f" ]] && echo "[OK] $f" || { echo "[MISSING] $f"; missing=1; }
done
[[ "$missing" -eq 0 ]] || { echo "[ERROR] Reviewer evidence incomplete. Nothing pushed."; exit 1; }

cat >> .gitignore <<'EOF'
udacity.txt
.env
.env.*
.aws/
*credentials*
.udacity_eval_only_venv/
.udacity_safe_v5_venv/
evidence/backups/
*.zip
EOF
awk '!seen[$0]++' .gitignore > .gitignore.tmp && mv .gitignore.tmp .gitignore

git branch -M main
if git remote get-url origin >/dev/null 2>&1; then git remote set-url origin "$REPO"; else git remote add origin "$REPO"; fi

git add .gitignore README_SUBMISSION.md output_eval_dataset.jsonl
git add evidence/02-classifier-prompt.png evidence/03-condition-expressions.png evidence/12-evaluation-results.png
git add evidence/18_evaluation_summary.json
git add evidence/18_RESUBMISSION_NEXT_STEPS.txt 2>/dev/null || true
git add evidence/evaluation_results 2>/dev/null || true
git add automation/evaluation_only.py automation/RUN_EVALUATION_ONLY.sh automation/PUSH_RESUBMISSION.sh

STAGED="$(git --no-pager diff --cached --name-only)"
if printf '%s\n' "$STAGED" | grep -Eqi 'udacity\.txt|\.env|credential|secret|session.?token|access.?key'; then
  echo "[ERROR] Credential-like file staged"; exit 1
fi
if git --no-pager diff --cached -U0 | grep -E '^\+' | grep -Ev '^\+\+\+' | grep -Eq '(AKIA|ASIA)[A-Z0-9]{16}'; then
  echo "[ERROR] AWS access key pattern found"; exit 1
fi

git diff --cached --quiet || git commit -m "Add reviewer-required evidence and Bedrock evaluation results"
git pull --rebase origin main
git push -u origin main
echo "RESUBMISSION PUSH SUCCESS"
echo "https://github.com/afidzulinn/udacity-aws-bedrock"
