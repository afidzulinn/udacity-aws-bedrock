# SAFE V5.5 — Audited Udacity Bedrock Flow + AgentCore automation

This replaces V1–V4.

## Why this design

AWS now says Amazon Bedrock Agents Classic is not open to new customers from
July 30, 2026 and directs new agent workloads to Amazon Bedrock AgentCore.
The AgentCore Runtime created during the earlier run is already READY, so SAFE
V5 reuses it and does not touch its role trust policy or deployment artifact.

## Safety behavior

SAFE V5.5 performs:

```text
isolated Python venv
        ↓
credentials/model/resource preflight
        ↓
generate complete Flow locally
        ↓
AWS validate_flow_definition
        ↓
ZERO validation errors required
        ↓
backup Flow + alias + bridge Lambda
        ↓
update bridge code only
        ↓
direct bridge→AgentCore smoke
        ↓
automatic bridge rollback if it fails
        ↓
narrow Flow→bridge invoke permission
        ↓
update + prepare Flow
        ↓
create version + v1 alias
        ↓
platform / other / bug-followup / bug-create smoke gates
        ↓
restore previous alias/DRAFT if smoke fails
        ↓
flow-tests.json
        ↓
course generate-eval-dataset.py
        ↓
reject JSONL if any [FLOW_ERROR]
        ↓
S3 + Bedrock Evaluation
        ↓
submission ZIP
```

SAFE V5.5 never:
- deletes AWS resources;
- calls `iam:UpdateAssumeRolePolicy`;
- redeploys the READY AgentCore Runtime;
- runs `aws configure`;
- uses Node/npm/CDK/Docker;
- upgrades the global Udacity Python environment;
- submits `udacity.txt`.

## Install

Delete/rename the previous automation directory, then extract this package so
the workspace looks like:

```text
project/starter/
  cloudformation-tool.yaml
  cloudformation-testing.yaml
  create_bug_report.py
  generate-eval-dataset.py
  flow-tests-template.json
  online_shop_faq.md
  requirements.txt
  udacity.txt
  automation/
    RUN_SAFE_V5.sh
    safe_project_v5.py
    build_submission_v5.py
    README_SAFE_V5.md
```

## Run

```bash
cd project/starter
chmod +x automation/RUN_SAFE_V5.sh
bash automation/RUN_SAFE_V5.sh
```

To finish Flow + automated JSONL first without starting the Evaluation job:

```bash
bash automation/RUN_SAFE_V5.sh --skip-evaluation
```

To wait longer for evaluation:

```bash
bash automation/RUN_SAFE_V5.sh --eval-wait-minutes 45
```

## One manual requirement remains

The rubric asks for screenshots from the authenticated AWS Console. SAFE V5.5
does not fabricate them.

After successful automation:

```bash
cat evidence/SCREENSHOTS_REQUIRED.md
```

Take those screenshots and place them in `evidence/`, then:

```bash
.udacity_safe_v5_venv/bin/python automation/build_submission_v5.py
```

Upload:

```text
customer-support-submission.zip
```

## Important course/API mismatch handled by V5

The Udacity Testing Framework page shows evaluation `taskType: "General"`.
Current AWS SDK/CLI documentation no longer lists `General`; current supported
model-evaluation task types include `Generation`.

SAFE V5.5 therefore uses:
- `taskType = Generation`
- `Builtin.Correctness`
- BYOI / precomputed inference response source `my-flow-app`
- evaluator `amazon.nova-pro-v1:0`

This is documented in the generated submission README.

## AgentCore follow-up limitation

AgentCore requires a unique runtimeSessionId per user/conversation. Bedrock's
Lambda Flow-node event exposes flowArn and flowAliasArn, but not an InvokeFlow
executionId. SAFE V5.5 therefore isolates each Flow invocation rather than reuse
one global session across customers.

That means an incomplete bug demonstrates the required follow-up question, but
a second independent Flow invocation does not safely inherit AgentCore's
in-memory state. This is explicitly documented for the reviewer.

## References

AWS Agents Classic maintenance:
https://docs.aws.amazon.com/bedrock/latest/userguide/agents-classic-maintenance-mode.html

AgentCore invocation/session guidance:
https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-invoke-agent.html

Bedrock Flow node types:
https://docs.aws.amazon.com/bedrock/latest/userguide/flows-nodes.html

Bedrock Flow conditions:
https://docs.aws.amazon.com/bedrock/latest/userguide/flows-ex-condition.html

Bedrock model evaluations:
https://docs.aws.amazon.com/bedrock/latest/userguide/model-evaluation-built-in-metrics.html


## V5.1 routing correction

The AWS validator in the Udacity lab returned:

`UnsatisfiedConnectionConditions` for the explicit `OtherRoute`.

V5.1 therefore uses the canonical fallback pattern:

```text
classification == "BUG_REPORT"         -> BugReportAgentCore
classification == "PLATFORM_QUESTION"  -> PlatformFAQ
default                                 -> OtherRequest
```

The classifier still has exactly three valid labels. Since `OTHER` is neither
BUG_REPORT nor PLATFORM_QUESTION, it deterministically reaches `default`.
Invalid classifier output also fails safe to the Other/human-support branch.


## V5.2 — AgentCore invocation IAM fix

AWS authorization for `bedrock-agentcore:InvokeAgentRuntime` applies to both
the runtime resource and the runtime endpoint resource.

For the runtime already created in this lab, the bridge role therefore needs:

```text
<runtime ARN>
<runtime ARN>/runtime-endpoint/DEFAULT
```

SAFE V5.5 adds a new narrow inline policy to the existing bridge Lambda role:

```json
{
  "Effect": "Allow",
  "Action": "bedrock-agentcore:InvokeAgentRuntime",
  "Resource": [
    "<runtime-arn>",
    "<runtime-arn>/runtime-endpoint/DEFAULT"
  ]
}
```

It does not edit the role trust policy.

After adding the IAM permission V5.2 first re-tests the existing bridge package.
If that package works, its Lambda code is left unchanged. The code
backup/update/rollback path is only used if a code/SDK issue remains.


## V5.3 — runtime preflight and canary deployment

V5.2 exposed an important distinction in Amazon Bedrock:

`validate_flow_definition` validates the Flow definition, but it does not
execute the foundation model. A whitespace-only stop sequence (`"\n"`) passed
Flow validation and was later rejected by Nova during `InvokeFlow`.

V5.3 fixes this structurally:

1. `stopSequences` is completely omitted. AWS documents it as optional.
2. Before any Flow mutation, the exact inline Prompt configurations are
   executed directly with `bedrock-runtime.converse`.
3. The classifier must return the raw strings exactly:
   - `BUG_REPORT`
   - `PLATFORM_QUESTION`
   - `OTHER`
4. Covered FAQ, uncovered FAQ, and OTHER prompts are runtime-tested too.
5. A new Flow version is first attached to `safe-v53-canary`.
6. Platform, OTHER, bug-follow-up and real DynamoDB ticket creation must all
   pass using the canary alias.
7. Only then is the tested version promoted to final alias `v1`.

This means a future runtime-only Prompt problem cannot replace the final alias
before it has been detected.


## V5.4 — follow-up semantics and Nova reasoning sanitization

The V5.3 canary returned a valid follow-up:

`Can you please describe the issue you're experiencing on the checkout page?`

The previous smoke gate was overly restrictive because it required particular
words such as `steps`, `browser`, or `environment`. The project rubric only
requires that incomplete bug reports produce follow-up questions so the agent
can collect additional information.

V5.4 therefore:
- accepts a genuine follow-up question/request for more information;
- still proceeds to the stronger complete-bug gate;
- requires the complete bug test to create a NEW DynamoDB ticket;
- rejects errors and empty responses;
- rejects any user-facing `<thinking>` reasoning blocks.

Amazon Nova documentation notes that tool-use reasoning may be returned inside
`<thinking>` tags. V5.4's bridge strips those blocks before returning text to
the Bedrock Flow customer-facing output.

The complete DynamoDB ticket gate remains authoritative: relaxing the wording
of the incomplete-bug smoke does NOT allow a non-working bug tool path to pass.


## V5.5 — fixes the actual AgentCore behavior

The previous runtime incorrectly treated:

`Environment: Chrome 120 on Windows 11`

as incomplete and asked for a computer/device model. That is stricter than the
project requirement.

V5.5 fixes the runtime instead of relaxing the test.

### Deterministic three-field behavior

Nova is called with a forced `create_bug_report` tool choice and a schema with
all three required fields:

- `description`
- `stepsToReproduce`
- `environment`

Nova acts as a structured extractor only.

The Runtime then validates the values itself:

- missing fields -> deterministic follow-up listing ONLY the missing fields;
- all three present -> invoke the provided `create_bug_report` Lambda
  immediately.

For `environment`, ANY explicit browser, OS, device, application, or app
version information is sufficient. In particular:

`Chrome 120 on Windows 11`

is explicitly defined as complete. A laptop/computer model is not required.

### Safe Runtime update

Before changing AgentCore, V5.5:
1. records the complete current Runtime configuration;
2. downloads and saves the current S3 code artifact;
3. uploads the candidate V5.5 artifact under a NEW S3 key;
4. calls the official `UpdateAgentRuntime` API without modifying IAM role or
   trust policy;
5. waits for Runtime and DEFAULT endpoint readiness;
6. tests an incomplete bug (must NOT write DynamoDB);
7. tests a complete bug with Chrome/Windows (MUST write DynamoDB);
8. automatically updates back to the previous artifact if either test fails.

Only after AgentCore itself passes does the automation proceed to the
Flow canary.

AWS references:
- UpdateAgentRuntime:
  https://docs.aws.amazon.com/boto3/latest/reference/services/bedrock-agentcore-control/client/update_agent_runtime.html
- Tool choice:
  https://docs.aws.amazon.com/bedrock/latest/APIReference/API_runtime_ToolChoice.html
- Nova tool troubleshooting:
  https://docs.aws.amazon.com/nova/latest/userguide/prompting-tool-troubleshooting.html
