# FixForward architecture

FixForward is a support desk run by four kinds of agents that share one Meko context.
A fix becomes shared memory only after a person approves it; a fix that stops working is
demoted; searches that come back weak are turned into knowledge articles and replayed.

```mermaid
flowchart LR
  T[Ticket] --> TR[Triage agent]
  TR -->|context_search| S[(fixforward-shared<br/>memory · knowledge · conversations<br/>artifacts · AMP Postgres)]
  TR --> SP{Specialist<br/>billing / api}
  SP -->|context_search, artifact_get| S
  SP -->|knowledgebase_search| B[(fixforward-billing)]
  SP -->|diagnostic tools| D[Account, logs, keys, invoices…]
  SP -->|new fix| C[Curator]
  C -->|memory_add candidate| ST[(fixforward-staging)]
  ST --> R[Reviewer<br/>human in the loop]
  R -->|approve| C
  C -->|memory_add, artifact_put| S
  C -->|reuse outcome| PG[(fixes table<br/>success / reopen)]
  PG -->|re-rank| SP
  C -->|3 clean reuses: memory_promote| S
  C -->|reopened: demote| PG
  G[Gap finder] -->|selflearning_status / shortfalls| S
  G -->|draft article| R
  R -->|approve| U[knowledgebase_upload_document] --> S
  U --> V[selflearning_verify]
```

## Components

| Module | Responsibility |
|---|---|
| `fixforward/meko.py` | MCP session to Meko, argument filling, datapack allow-lists, Free-plan meter, call events |
| `fixforward/policy.py` | Which agent may read which datapack; only the curator writes shared context |
| `fixforward/agents.py` | Triage, specialists, review, curation, outcome tracking (graduation and demotion) |
| `fixforward/rerank.py` | Meko relevance × Laplace-smoothed fix success rate from Postgres |
| `fixforward/gaps.py` | Self-learning loop |
| `fixforward/pipeline.py` | Ticket state machine `new → triaged → proposed → resolved / reopened / escalated` |
| `fixforward/store.py`, `migrations/` | Postgres tables `runs`, `tickets`, `steps`, `fixes`, `fix_candidates`, `kb_gaps` |
| `fixforward/web/` | Dashboard: live trace, review queue, metrics |
| `fixforward/run.py`, `fixforward/bench.py` | Benchmark runs and result tables |
| `data/generate.py` | Deterministic synthetic product, docs, tickets and diagnostic observations |
| `scripts/setup_meko.py` | Datapacks, knowledge upload, AMP Postgres |
| `scripts/replay_github.py` | Real-world replay on public GitHub duplicate issues |

## Design decisions

1. **One Meko entry point.** Agents never talk to MCP directly, so every call is attributed, metered and visible in the trace.
2. **Single writer.** Only the curator changes shared context. Specialists propose; the reviewer decides; the curator writes. This prevents unreviewed or conflicting fixes from spreading.
3. **Quarantine by datapack.** Candidates live in a datapack no support agent can search, so an unapproved fix cannot be retrieved by accident.
4. **Outcomes in Postgres, relevance in Meko.** Meko ranks by meaning; Postgres knows whether a fix actually held. FixForward multiplies the two.
5. **Graduation and demotion follow Meko's semantics.** Promotion is one-way and promoted memories are immutable, so fixes graduate only after three clean reuses, and a graduated fix that fails is demoted through Postgres weights while the replacement fix is written as a new memory.

## How it differs from similar designs

| Design | What is shared | Who decides | What happens when a fix stops working |
|---|---|---|---|
| Store every answer (mem0 support cookbook) | every resolved conversation | nobody | old answer keeps being retrieved |
| Shared block, last writer wins (Letta multi-agent) | latest note per topic | whichever agent wrote last | overwritten, history lost |
| FixForward | approved fixes, runbooks, outcomes | a person approves; curator writes | reopen demotes it, the replacement is learned, success rates re-rank |
