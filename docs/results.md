# FixForward results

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

## Main comparison

Runs: 2 baseline and 2 FixForward + Meko runs over the same 80 tickets (mean ± standard deviation across runs; accuracy intervals pool the runs).

| Group | n | Mode | Input tokens | Diagnostic steps | LLM calls | Time to answer (s) | Accuracy (95% CI) | Answer quality (1-5) | Reuse rate | Wrong reuse |
|---|---|---|---|---|---|---|---|---|---|---|
| first | 13 | baseline | 35268 ± 765 | 1.23 | 3.58 | 13.9 | 77% (58%–89%) | 4.73 | 0% | 0.0 |
| first | 13 | meko | 7013 ± 420 | 1.77 | 3.19 | 17.5 | 77% (58%–89%) | 4.69 | 0% | 0.0 |
| repeat | 35 | baseline | 34864 ± 1126 | 1.23 | 3.54 | 14.4 | 100% (95%–100%) | 4.79 | 0% | 0.0 |
| repeat | 35 | meko | 6471 ± 324 | 1.66 | 2.77 | 17.0 | 100% (95%–100%) | 4.71 | 73% | 0.0 |
| validate | 24 | baseline | 34281 ± 829 | 1.27 | 3.50 | 14.4 | 100% (93%–100%) | 4.83 | 0% | 0.0 |
| validate | 24 | meko | 6502 ± 637 | 1.75 | 2.88 | 16.0 | 100% (93%–100%) | 4.67 | 46% | 0.0 |
| unknown | 8 | baseline | 40241 ± 3629 | 1.38 | 3.94 | 17.0 | 94% (72%–99%) | 1.00 | 0% | 0.0 |
| unknown | 8 | meko | 9495 ± 361 | 2.12 | 4.12 | 21.1 | 94% (72%–99%) | 1.00 | 0% | 0.0 |
| all | 80 | baseline | 35292 ± 503 | 1.26 | 3.58 | 14.5 | 96% (91%–98%) | 4.41 | 0% | 0.0 |
| all | 80 | meko | 6871 ± 55 | 1.75 | 3.01 | 17.2 | 96% (91%–98%) | 4.33 | 46% | 0.0 |

<p>Table 1. Baseline vs FixForward + Meko by ticket group</p>

Headline (repeat tickets):

- input tokens per repeat ticket: **-81%**
- model calls per repeat ticket: **-22%**
- diagnostic steps per repeat ticket: **+35%**
- time to answer per repeat ticket: **+18%**
- accuracy on repeats (Meko vs baseline): **100% vs 100%**

## Ablations (learn segment: the first 48 tickets of each run)

| Variant | n | Accuracy (95% CI) | Input tokens / ticket | Repeat tickets: input tokens | Repeat tickets: LLM calls | Repeat tickets: time to answer (s) | Reuse rate | Wrong fixes stored | Wrong reuses |
|---|---|---|---|---|---|---|---|---|---|
| Baseline: 12 docs in every prompt | 48 | 94% (83%–98%) | 34246 | 34068 | 3.49 | 12.6 | 0% | 0 | 0 |
| Baseline: 60 docs in every prompt | 48 | 94% (83%–98%) | 101687 | 102202 | 3.43 | 16.7 | 0% | 0 | 0 |
| Meko retrieval, no fix memory | 48 | 94% (83%–98%) | 5571 | 5433 | 3.63 | 20.1 | 0% | 0 | 0 |
| FixForward (review gate) | 48 | 94% (83%–98%) | 6370 | 6242 | 2.69 | 16.7 | 50% | 0 | 0 |
| FixForward, 60 docs in the knowledge base | 48 | 92% (80%–97%) | 5200 | 5219 | 3.00 | 18.7 | 31% | 0 | 0 |
| Store every answer, no review | 48 | 94% (83%–98%) | 6034 | 5736 | 2.54 | 14.9 | 50% | 3 | 0 |
| Simulated reviewer error 20% (same seeded draws, see notes) | 48 | 94% (83%–98%) | 5448 | 5424 | 2.94 | 17.1 | 33% | 0 | 0 |
| Simulated reviewer error 50% (same seeded draws, see notes) | 48 | 94% (83%–98%) | 5430 | 5370 | 3.03 | 18.0 | 29% | 0 | 0 |

<p>Table 2. Ablations</p>

## Real-world replay: public GitHub duplicate issues

40 pairs from astral-sh/uv and astral-sh/ruff: an issue later closed as a duplicate and the issue it duplicates. The original issue and its maintainer answer are remembered as an approved fix; the agent must name the original when the duplicate arrives. Baseline: all 40 known issues in the prompt. Meko: `context_search` over shared memory, top 5 results.

| Mode | n | Accuracy | Input tokens / issue | Top-1 retrieval | Top-3 retrieval |
|---|---|---|---|---|---|
| baseline | 40 | 45% | 9346 | – | – |
| meko | 40 | 78% | 1603 | 75% | 92% |

<p>Table 3. Real-world replay</p>

## Self-learning loop

| Weak search (from Meko self-learning) | Article | Decision | `selflearning_verify` |
|---|---|---|---|
| Duplicate entry on a customer card Several customers say their banking app shows our charg… | Customer sees a duplicate charge in their banking app while Ledgerline shows one payment | approved | improved |
| Duplicate charges during a busy period During a traffic spike on November 6, several custo… | – | rejected | – |

<p>Table 4. Knowledge gaps closed</p>

## What the numbers say

1. **Shared memory makes repeat work cheaper, not less accurate.** On repeat tickets FixForward sends 81% fewer input tokens (6.5k vs 34.9k per ticket) and makes 22% fewer model calls (2.77 vs 3.54), with the same accuracy (100% in both modes over 70 repeat tickets). Answer quality from the independent judge is within 0.1 points (4.71 vs 4.79 out of 5).
2. **The gap grows with the knowledge base.** With 60 documents instead of 12 (both modes rerun on the learn segment), the baseline sends 102k input tokens per repeat ticket while FixForward sends 5.2k (−95%), at 94% vs 92% accuracy. The baseline's time to answer rises from 12.6 s to 16.7 s; FixForward's moves from 16.7 s to 18.7 s, so the time gap narrows from 4.1 s to 2.0 s. This is a single run per setting on the learn segment. With 60 documents the agents reused remembered fixes less often (31% of tickets vs 50%); the specialist more often diagnosed from the documents instead, and this single run does not isolate why. If both times kept growing linearly with the number of documents (an assumption from two points, not a measurement), the baseline would become slower than FixForward at roughly 105 documents.
3. **Collective fix memory adds to retrieval alone.** Compared with Meko retrieval without fix memory, approved fixes cut model calls on repeat tickets by 26% (2.69 vs 3.63) and time to answer by 17% (16.7 s vs 20.1 s).
4. **Review keeps wrong fixes out.** Storing every answer (the support-inbox pattern) put all three injected wrong diagnoses into shared memory; the review gate stored none. In these runs the verification step stopped the stored wrong fixes from being reused, so the damage stayed latent rather than visible as wrong answers.
5. **Real duplicates are found.** On 40 real duplicate issues from two public GitHub projects, Meko returned the original issue first for 75% of duplicates and in the top three for 92%, and the agent named the right original 78% of the time (baseline with all 40 issues in the prompt: 45%) with 83% fewer input tokens. Most baseline misses were not wrong picks but refusals: with 40 long issues in one prompt it answered "none" 19 times (18 right, 3 wrong picks), while the agent reading Meko's top 5 answered "none" 7 times (31 right, 2 wrong picks). The replay is small (40 remembered originals) and only tests finding the earlier answer, not resolving the issue.
6. **Self-learning closes real gaps.** A weak search about a duplicate card entry (a cause the product docs do not cover) became an approved article; Meko's replay of the search reported `improved`.

## What the numbers do not show

- **Time and tool calls.** FixForward answers repeat tickets 18% slower (17.0 s vs 14.4 s) and makes more diagnostic tool calls (1.66 vs 1.23). Each Meko call is a network round trip (about 1–3 s from our test machine), and FixForward verifies a remembered fix with one diagnostic call before reusing it. With a small knowledge base the stuffed prompt is still fast; the gap narrows as the knowledge base grows (point 2) but had not closed at 60 documents.
- **Synthetic support data.** Tickets, documents and tool outputs are generated. The real-world replay uses real user issues but only tests finding the earlier answer.
- **Simulated reviewer.** Benchmark reviews use a supervisor simulator that knows the ground truth. Its error draw is seeded per ticket, so the 20% and 50% error runs drew the same numbers for the two wrong candidates that reached review, and both were rejected each time; these runs do not measure how often an imperfect reviewer lets a fix through. What happens when wrong fixes do get in is shown by the store-every-answer run (three stored, none reused because verification rejected them). The third injected error never became a candidate because an approved fix for that cause already existed. Human review is shown in the dashboard, not measured.
- **Escalations.** For the eight tickets whose cause is in no catalog, both modes escalated correctly in most cases, but the agents did not write a holding reply to the customer, so the judge scored those replies 1.
- **Two runs per mode** with one agent model (DeepSeek V4.1 Flash). Standard deviations are across two runs.
