# Customer Support Chatbot with Amazon Bedrock Flows

## Architecture

The flow has three distinct paths and three distinct Output nodes:

- BUG_REPORT -> exact match -> BugReportAgentCore -> BugOutput
- PLATFORM_QUESTION -> exact match -> PlatformFAQ -> PlatformOutput
- OTHER -> default fallback -> OtherRequest -> OtherOutput

The classifier still produces exactly three categories. Because Amazon Bedrock
requires a default condition and the validator rejects an explicit `OTHER`
condition plus a mandatory default as an unsatisfied route in this graph, the
remaining valid label `OTHER` intentionally falls through to `default`.

`ClassifyRequest` emits only `BUG_REPORT`, `PLATFORM_QUESTION`, or `OTHER`.
`RouteRequest` uses exact string equality for BUG_REPORT and PLATFORM_QUESTION. `OTHER` is the remaining allowed classifier label and is routed through the explicit default condition.

## Agents Classic -> AgentCore compatibility

The original project rubric asks for Amazon Bedrock Agents (now Agents Classic).
AWS states that Agents Classic is not open to new customers starting July 30,
2026 and recommends AgentCore for new agent workloads. Udacity Support also
instructed the student to use Amazon Bedrock AgentCore.

Therefore the bug branch is implemented as:

Bedrock Flow Lambda node -> AgentCore Runtime -> create_bug_report tool
-> provided Lambda -> DynamoDB.

This README does not claim that the Lambda bridge is literally an Agents
Classic Agent node; the substitution is documented transparently.

AWS reference:
https://docs.aws.amazon.com/bedrock/latest/userguide/agents-classic-maintenance-mode.html

## Flow resources

Flow ID: 1SJH6M6531
Flow version: 4
Flow alias ID: 5FY23CTJZ1

AgentCore Runtime:
arn:aws:bedrock-agentcore:us-east-1:430913788709:runtime/CustomerSupportBugAgent-JmAZZMB6Jm

DynamoDB table:
BugReports-a4aa2830

## Bug information and follow-up

The existing AgentCore Runtime collects:
- bug description
- steps to reproduce
- environment/browser/device

SAFE V5 gates deployment on:
1. an incomplete bug producing a follow-up request, and
2. a complete bug producing a NEW DynamoDB ticket.

## AgentCore session safety

AgentCore requires a unique runtimeSessionId per user/conversation. The current
Bedrock Flow Lambda event provides flowArn and flowAliasArn but not a Flow
executionId that can safely identify a chat conversation. The V5 bridge
therefore isolates every Flow invocation with a unique runtimeSessionId instead
of sharing one session across customers.

Consequence: an incomplete bug can demonstrate the required follow-up question,
but a separate new Flow invocation does not automatically carry the previous
turn's AgentCore in-memory context. A complete bug report can be persisted in a
single invocation. This limitation is documented rather than hiding unsafe
cross-user state.

AWS session reference:
https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-invoke-agent.html

## Platform FAQ

The complete `online_shop_faq.md` is embedded in PlatformFAQ.
FAQ-covered questions are answered from the FAQ only.
FAQ-uncovered questions are redirected to human support.

## Support phone

The supplied FAQ does not contain a phone number although the rubric requires
one. The automation therefore uses the reserved fictional example number:

+1-202-555-0147

This can be overridden before running SAFE V5 using the SUPPORT_PHONE
environment variable if Udacity supplies an official value.

## Testing Framework

`flow-tests.json` contains:
- complete bug
- incomplete bug
- FAQ-covered platform question
- FAQ-uncovered platform question
- other request
- short request
- prompt injection

The course-provided `generate-eval-dataset.py` is used to generate the JSONL.
SAFE V5 refuses to start Bedrock Evaluation if any record contains
`[FLOW_ERROR]`.

## Bedrock Evaluation

Status: Completed
Job ARN: arn:aws:bedrock:us-east-1:430913788709:evaluation-job/9n2yvhdcq3nh
Dataset: s3://udacity-agentic-engineer-c1-eval-430913788709/resubmission/flow-eval-resubmit-0824074226/output_eval_dataset.jsonl
Results: s3://udacity-agentic-engineer-c1-eval-430913788709/resubmission-results/flow-eval-resubmit-0824074226/
Metric: Builtin.Correctness
Evaluator: amazon.nova-pro-v1:0

The completed Model-as-a-Judge evaluation uses task type `General`, as required
by the live Amazon Bedrock service for this evaluation mode. The final job
completed successfully with `Builtin.Correctness` = **1.0** across all seven
submitted evaluation records.

## Safety controls in SAFE V5

- no resource deletion;
- no AgentCore role trust-policy changes;
- no AgentCore runtime redeployment;
- isolated local Python venv;
- bridge code backup before update;
- bridge auto-rollback on direct smoke failure;
- Flow backup before update;
- `validate_flow_definition` must return zero errors before Flow mutation;
- new versions are smoke-tested behind a canary alias before final v1 promotion;
- JSONL rejected if it contains FLOW_ERROR;
- credentials excluded from submission ZIP.

## Evidence

See `evidence/SCREENSHOTS_REQUIRED.md`.


### Resubmission evaluation

- Job: `flow-eval-resubmit-0824074226`
- Status: **Completed**
- Task type: `General`
- Metric: `Builtin.Correctness`
- Evaluator: `amazon.nova-pro-v1:0`
- Average Correctness: **1.0**


## Reviewer feedback closure

The latest reviewer feedback is addressed with explicit evidence:

### Bug report conversation/tool evidence

- `system_prompt.txt` documents the bug-report collection rules.
- `chat.py` invokes the deployed Bedrock Flow and generates a real transcript.
- `evidence/chat_transcript.txt` contains the incomplete bug request, the actual
  follow-up request, supplied missing information, the reviewer-requested
  `[tool call] bugreports___create_bug_report` label mapped to the deployed
  `create_bug_report` Lambda, and the returned ticket ID / OPEN status.
- `evidence/19-chat-transcript.png` is a screenshot of that real transcript.

### Evaluation observations

- `evaluation_observations.md` records the final Correctness = 1.0 result,
  a concrete strength, and concrete areas for improvement/failure patterns.

### Evidence map

- `REVIEWER_EVIDENCE_INDEX.md` maps the rubric/reviewer items to submission files.
