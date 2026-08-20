# Required screenshots before final Udacity upload

Automation cannot truthfully fabricate screenshots from your authenticated AWS
Console. Capture these after SAFE V5 succeeds:

1. `01-full-flow.png`
   Full customer_support_flow graph, showing all three branches and outputs.

2. `02-classifier-prompt.png`
   ClassifyRequest configuration with the three exact labels.

3. `03-condition-expressions.png`
   RouteRequest exact expressions for BUG_REPORT and PLATFORM_QUESTION, plus the default condition used for OTHER/fallback.

4. `04-agentcore-runtime.png`
   CustomerSupportBugAgent Runtime in READY status.

5. `05-bug-created-flow.png`
   Complete bug Flow test showing ticket creation.

6. `06-bug-followup-flow.png`
   Incomplete bug Flow test showing follow-up questions.

7. `07-dynamodb-ticket.png`
   BugReports table item created through the Flow.

8. `08-faq-prompt.png`
   PlatformFAQ node with embedded FAQ visible.

9. `09-faq-covered.png`
   Covered FAQ response, e.g. delivery question.

10. `10-faq-uncovered.png`
    Uncovered FAQ response with support phone +1-202-555-0147.

11. `11-other-request.png`
    OTHER response with support phone +1-202-555-0147.

12. `12-evaluation-results.png`
    Completed Bedrock Evaluation and Correctness result.

13. `13-udacity-support-agentcore.png` STRONGLY RECOMMENDED
    Udacity Support message that explicitly instructed use of AgentCore because
    Agents Classic cannot be created in new accounts.

Put the PNG files in `evidence/`, then rebuild:

    .udacity_safe_v5_venv/bin/python automation/build_submission_v5.py
