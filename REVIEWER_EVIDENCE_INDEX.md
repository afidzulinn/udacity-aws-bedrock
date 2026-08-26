# Reviewer Evidence Index

## Classification and routing
- Full Flow diagram: `evidence/01.png`
- Classifier prompt: `evidence/02-classifier-prompt.png`
- Condition expressions: `evidence/03-condition-expressions.png`

## Bug report path
- Bug behavior/instructions: `system_prompt.txt`
- Executable transcript generator: `chat.py`
- Real transcript produced by the deployed Flow: `evidence/chat_transcript.txt`
- Optional screenshot of that transcript: `evidence/19-chat-transcript.png`
- Existing complete/follow-up/DynamoDB evidence remains in `evidence/`.

The transcript contains the reviewer-requested line:
`[tool call] bugreports___create_bug_report`

The transcript generator prints that line only after a real Flow response has returned a created ticket ID and OPEN status. The label is documented as the reviewer/course harness alias mapped to the deployed `create_bug_report` Lambda tool.

## Testing and evaluation
- Test suite: `flow-tests.json`
- Evaluation JSONL: `output_eval_dataset.jsonl`
- Evaluation screenshot: `evidence/12-evaluation-results.png`
- Evaluation summary: `evidence/18_evaluation_summary.json`
- Written observations: `evaluation_observations.md`

Final evaluation: Completed, Builtin.Correctness, 7 records, average Correctness **1.0**.
