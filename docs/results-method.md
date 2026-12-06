## Method

**Task.** 80 synthetic support tickets for Ledgerline, a fictional payments API, processed in a fixed order:
48 *learn* tickets (12 root causes in four groups of look-alike symptoms, each cause 3–4 times, 36 English and 12 Korean),
24 *validate* tickets (causes seen in the learn segment, new wording, half Korean) and 8 *unknown* tickets
(causes that are in no catalog, written to look like known ones). Three learn tickets carry an injected wrong
diagnosis (a hallucinating specialist). After ticket 32 the product retires webhook signature v1, so a fix that
was correct before stops working (drift). Ground truth is a root-cause id per ticket plus reference resolution steps.

**Agents.** Triage, an API specialist, a billing specialist, a reviewer and a curator. Specialists diagnose with
eight simulated diagnostic tools (account status, API key scopes, webhook delivery logs, recent API errors,
invoice history, payment method status, rate limits, region settings); each ticket has its own tool outputs.

**Modes.**
- *Baseline*: no shared memory. Every specialist prompt contains the full product documentation (12 documents,
  the usual way to give an agent context), and every ticket is diagnosed from scratch.
- *FixForward + Meko*: one `context_search` per ticket over memory, knowledge and this run's conversations;
  approved fixes are written to shared memory by the curator, re-ranked by Postgres outcome statistics, and
  reused after one verification call; proven fixes skip routing (fast lane).

Both modes use the same model (DeepSeek V4.1 Flash, reasoning effort low, temperature 0), the same prompts, the
same tools and the same ticket order. The reviewer in benchmark runs is a simulated support lead that approves a
candidate when it matches the ground truth; in the dashboard a person approves.

**Metrics.** Accuracy = predicted root cause equals the ground truth (for unknown tickets: the agent escalates).
Input tokens, LLM calls and diagnostic tool calls per ticket. Time to answer = wall time until the customer reply
exists (curation and audit writes happen afterwards). Answer quality = 1–5 score from a judge model of a different
family (GLM-5.3 Flash) that compares the reply with the reference resolution. Reuse = the specialist concluded
with a remembered fix id. Wrong reuse = a remembered fix was reused and the answer was wrong.
Groups: *first* (first time a cause appears), *repeat* (cause seen before in the run), *validate*, *unknown*.
Proportions carry Wilson 95% confidence intervals.
