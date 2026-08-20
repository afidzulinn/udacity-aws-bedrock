#!/usr/bin/env python3
"""Build final Udacity ZIP while explicitly excluding credentials."""

from pathlib import Path
import shutil
import zipfile

STARTER = Path.cwd()
EVIDENCE = STARTER / "evidence"
SUBMISSION = STARTER / "submission"
AUTOMATION = STARTER / "automation"
OUTPUT = STARTER / "customer-support-submission.zip"

if SUBMISSION.exists():
    shutil.rmtree(SUBMISSION)
SUBMISSION.mkdir(parents=True)

for name in [
    "README_SUBMISSION.md",
    "cloudformation-tool.yaml",
    "cloudformation-testing.yaml",
    "create_bug_report.py",
    "generate-eval-dataset.py",
    "flow-tests-template.json",
    "flow-tests.json",
    "online_shop_faq.md",
    "requirements.txt",
    "output_eval_dataset.jsonl",
]:
    source = STARTER / name
    if source.exists():
        shutil.copy2(source, SUBMISSION / name)

if EVIDENCE.exists():
    shutil.copytree(EVIDENCE, SUBMISSION / "evidence")

automation_dst = SUBMISSION / "automation"
automation_dst.mkdir()
for name in [
    "RUN_SAFE_V5_5.sh",
    "safe_project_v5_5.py",
    "build_submission_v5.py",
    "README_SAFE_V5_5.md",
]:
    source = AUTOMATION / name
    if source.exists():
        shutil.copy2(source, automation_dst / name)

# Defense in depth: credential-like filenames never leave the workspace.
for path in list(SUBMISSION.rglob("*")):
    if not path.is_file():
        continue
    filename = path.name.lower()
    if (
        filename == "udacity.txt"
        or filename.startswith(".env")
        or "credential" in filename
        or "access_key" in filename
        or "secret_key" in filename
        or "session_token" in filename
    ):
        path.unlink()

if OUTPUT.exists():
    OUTPUT.unlink()

with zipfile.ZipFile(OUTPUT, "w", zipfile.ZIP_DEFLATED) as archive:
    for path in sorted(SUBMISSION.rglob("*")):
        if path.is_file():
            archive.write(path, path.relative_to(SUBMISSION))

print(f"Created: {OUTPUT}")
print(f"ZIP size: {OUTPUT.stat().st_size / 1024 / 1024:.2f} MB")
print("Credential-like files excluded.")
