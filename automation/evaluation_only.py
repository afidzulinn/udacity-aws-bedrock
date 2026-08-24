
import json, os, re, sys, time
from datetime import datetime, timezone
from pathlib import Path
import boto3
from botocore.exceptions import ClientError

REGION="us-east-1"
STACK_NAME="bug-report-testing-stack"
EVALUATOR_MODEL="amazon.nova-pro-v1:0"
DATASET=Path("output_eval_dataset.jsonl")
EVIDENCE=Path("evidence")
README=Path("README_SUBMISSION.md")

def log(level,msg): print(f"[{level:<5}] {msg}", flush=True)
def ok(msg): log("OK",msg)
def info(msg): log("INFO",msg)
def warn(msg): log("WARN",msg)
def fail(msg): print(f"\n[ERROR] {msg}", file=sys.stderr); raise SystemExit(1)
def c(name): return boto3.client(name, region_name=REGION)
def clean(v): return None if v is None else v.strip().replace("\r","").replace("\n","")

def load_credentials():
    creds=Path("udacity.txt")
    if creds.exists():
        lines=creds.read_text(encoding="utf-8",errors="replace").splitlines()
        def after(pattern):
            seen=False
            for raw in lines:
                line=clean(raw)
                if seen and line: return line
                if re.search(pattern,line or "",flags=re.I): seen=True
            return None
        ak=after(r"aws\s+access\s+key\s+id")
        sk=after(r"secret\s+access\s+key")
        st=after(r"session\s+token")
        if not all((ak,sk,st)): fail("Could not parse udacity.txt")
        os.environ["AWS_ACCESS_KEY_ID"]=ak
        os.environ["AWS_SECRET_ACCESS_KEY"]=sk
        os.environ["AWS_SESSION_TOKEN"]=st
    else:
        for k in ("AWS_ACCESS_KEY_ID","AWS_SECRET_ACCESS_KEY","AWS_SESSION_TOKEN"):
            if not clean(os.getenv(k)): fail(f"{k} missing")
    os.environ["AWS_REGION"]=REGION
    os.environ["AWS_DEFAULT_REGION"]=REGION
    ident=c("sts").get_caller_identity()
    ok(f"AWS auth works. Account={ident['Account']} Region={REGION}")

def validate_dataset():
    if not DATASET.exists(): fail("output_eval_dataset.jsonl not found")
    rows=[]
    for i,raw in enumerate(DATASET.read_text(encoding="utf-8").splitlines(),1):
        if not raw.strip(): continue
        try: obj=json.loads(raw)
        except Exception as exc: fail(f"Invalid JSONL line {i}: {exc}")
        for key in ("prompt","referenceResponse","modelResponses"):
            if key not in obj: fail(f"Line {i} missing {key}")
        if "[FLOW_ERROR]" in json.dumps(obj): fail(f"Line {i} contains [FLOW_ERROR]")
        rows.append(obj)
    if len(rows)<3: fail(f"Only {len(rows)} rows")
    ok(f"Dataset validated: {len(rows)} rows, zero FLOW_ERROR")

def get_outputs():
    stack=c("cloudformation").describe_stacks(StackName=STACK_NAME)["Stacks"][0]
    outputs={x["OutputKey"]:x["OutputValue"] for x in stack.get("Outputs",[])}
    bucket=outputs.get("EvalDatasetBucketName")
    role=outputs.get("BedrockEvalRoleArn")
    if not bucket or not role: fail("Testing stack outputs incomplete")
    ok(f"Evaluation bucket: {bucket}")
    return bucket,role

def check_evaluator():
    try:
        r=c("bedrock-runtime").converse(
            modelId=EVALUATOR_MODEL,
            messages=[{"role":"user","content":[{"text":"Reply only OK"}]}],
            inferenceConfig={"maxTokens":5,"temperature":0.0},
        )
        if not r.get("output"): fail("Nova Pro returned no output")
        ok(f"Evaluator model access works: {EVALUATOR_MODEL}")
    except ClientError as exc:
        err=exc.response.get("Error",{})
        fail(f"Evaluator access failed: {err.get('Code')}: {err.get('Message')}")

def create_job(bucket,role):
    stamp=datetime.now(timezone.utc).strftime("%m%d%H%M%S")
    job_name=f"flow-eval-resubmit-{stamp}".lower()
    input_key=f"resubmission/{job_name}/output_eval_dataset.jsonl"
    result_prefix=f"resubmission-results/{job_name}/"
    s3=c("s3")
    s3.upload_file(str(DATASET),bucket,input_key)
    dataset_uri=f"s3://{bucket}/{input_key}"
    result_uri=f"s3://{bucket}/{result_prefix}"
    ok(f"Uploaded JSONL: {dataset_uri}")
    try:
        # LIVE SERVICE REQUIREMENT: Model-as-a-Judge accepts taskType="General".
        created=c("bedrock").create_evaluation_job(
            jobName=job_name,
            jobDescription="Udacity Flow resubmission correctness evaluation",
            applicationType="ModelEvaluation",
            roleArn=role,
            evaluationConfig={"automated":{
                "datasetMetricConfigs":[{
                    "taskType":"General",
                    "dataset":{"name":"flow-eval-dataset","datasetLocation":{"s3Uri":dataset_uri}},
                    "metricNames":["Builtin.Correctness"]
                }],
                "evaluatorModelConfig":{"bedrockEvaluatorModels":[{"modelIdentifier":EVALUATOR_MODEL}]}
            }},
            inferenceConfig={"models":[{"precomputedInferenceSource":{"inferenceSourceIdentifier":"my-flow-app"}}]},
            outputDataConfig={"s3Uri":result_uri},
        )
    except ClientError as exc:
        err=exc.response.get("Error",{})
        fail(f"CreateEvaluationJob failed: {err.get('Code')}: {err.get('Message')}")
    return {
        "jobName":job_name,"jobArn":created["jobArn"],
        "datasetS3Uri":dataset_uri,"resultsS3Uri":result_uri,
        "bucket":bucket,"resultsPrefix":result_prefix,"taskType":"General"
    }

def wait_job(job):
    bedrock=c("bedrock"); deadline=time.time()+45*60; last=None
    while time.time()<deadline:
        cur=bedrock.get_evaluation_job(jobIdentifier=job["jobArn"])
        status=cur["status"]
        if status!=last: info(f"Evaluation status: {status}"); last=status
        if status=="Completed": job["status"]=status; ok("Bedrock Evaluation completed"); return job
        if status in ("Failed","Stopped"): fail(f"Evaluation ended with {status}: {cur.get('failureMessages')}")
        time.sleep(20)
    fail("Evaluation did not complete within 45 minutes")

def download_results(job):
    EVIDENCE.mkdir(exist_ok=True)
    outdir=EVIDENCE/"evaluation_results"; outdir.mkdir(exist_ok=True)
    s3=c("s3"); files=[]
    for page in s3.get_paginator("list_objects_v2").paginate(Bucket=job["bucket"],Prefix=job["resultsPrefix"]):
        for obj in page.get("Contents",[]):
            key=obj["Key"]
            if key.endswith("/"): continue
            local=outdir/key.replace("/","__")
            s3.download_file(job["bucket"],key,str(local)); files.append(local)
    ok(f"Downloaded {len(files)} evaluation result artifact(s)")
    return files

def extract_scores(files):
    scores=[]
    def walk(obj):
        if isinstance(obj,dict):
            metric=obj.get("metricName"); result=obj.get("result")
            if isinstance(metric,str) and "correctness" in metric.lower() and isinstance(result,(int,float)):
                scores.append(float(result))
            for v in obj.values(): walk(v)
        elif isinstance(obj,list):
            for v in obj: walk(v)
    for path in files:
        if path.suffix.lower() not in (".json",".jsonl"): continue
        for raw in path.read_text(encoding="utf-8",errors="replace").splitlines():
            if not raw.strip(): continue
            try: walk(json.loads(raw))
            except Exception: pass
    return scores

def update_readme(summary):
    if not README.exists(): return
    text=README.read_text(encoding="utf-8")
    for pattern,repl in {
        r"Status:\s*Skipped":f"Status: {summary['status']}",
        r"Job ARN:\s*Skipped":f"Job ARN: {summary['jobArn']}",
        r"Dataset:\s*Skipped":f"Dataset: {summary['datasetS3Uri']}",
        r"Results:\s*Skipped":f"Results: {summary['resultsS3Uri']}",
    }.items():
        text=re.sub(pattern,repl,text)
    if "### Resubmission evaluation" not in text:
        text += f"""

### Resubmission evaluation

- Job: `{summary['jobName']}`
- Status: **{summary['status']}**
- Task type: `{summary['taskType']}`
- Metric: `Builtin.Correctness`
- Evaluator: `{EVALUATOR_MODEL}`
- Average Correctness: **{summary['averageCorrectness']}**
"""
    README.write_text(text,encoding="utf-8")
    ok("README_SUBMISSION.md updated")

def main():
    print("="*72)
    print(" Udacity Bedrock EVALUATION ONLY")
    print(" No Flow / AgentCore / Lambda / DynamoDB mutation")
    print("="*72)
    load_credentials(); validate_dataset(); check_evaluator()
    bucket,role=get_outputs()
    job=wait_job(create_job(bucket,role))
    files=download_results(job)
    scores=extract_scores(files)
    avg=round(sum(scores)/len(scores),4) if scores else "See Bedrock console"
    if scores: ok(f"Average Correctness: {avg}")
    else: warn("Could not parse Correctness automatically; use console report")
    summary={
        "jobName":job["jobName"],"jobArn":job["jobArn"],"status":job["status"],
        "taskType":job["taskType"],"metric":"Builtin.Correctness",
        "evaluatorModel":EVALUATOR_MODEL,"datasetS3Uri":job["datasetS3Uri"],
        "resultsS3Uri":job["resultsS3Uri"],"correctnessScores":scores,
        "averageCorrectness":avg,"completedAtUtc":datetime.now(timezone.utc).isoformat()
    }
    EVIDENCE.mkdir(exist_ok=True)
    (EVIDENCE/"18_evaluation_summary.json").write_text(json.dumps(summary,indent=2),encoding="utf-8")
    (EVIDENCE/"18_RESUBMISSION_NEXT_STEPS.txt").write_text(
        f"""Evaluation completed.

Job name: {job['jobName']}
Status: {job['status']}
Average Correctness: {avg}

Required screenshots before resubmission:
- evidence/02-classifier-prompt.png
- evidence/03-condition-expressions.png
- evidence/12-evaluation-results.png

For evaluation screenshot:
Amazon Bedrock -> Evaluations / Model evaluations -> {job['jobName']}

Then run:
bash automation/PUSH_RESUBMISSION.sh
""",encoding="utf-8")
    update_readme(summary)
    print("\nEVALUATION COMPLETE")
    print(f"Job: {job['jobName']}")
    print(f"Average Correctness: {avg}")
    print("Now capture 02, 03, and 12 screenshots, then run PUSH_RESUBMISSION.sh")

if __name__=="__main__":
    main()
