# How FixForward uses Meko

Every Meko call goes through `fixforward/meko.py` (`MekoClient.call`). The client fills in
`conversation_id`, `agent_id` and the datapack id for the agent's role, checks the agent's
datapack allow-list (`fixforward/policy.py`), meters the Free-plan lifetime quotas, and sends
each call to the event bus so the dashboard and the Postgres `steps` table record the same trace.

## Datapacks

| Datapack | Holds | Read by | Written by |
|---|---|---|---|
| `fixforward-shared` | Product docs (knowledge), approved fixes (memory), graduated fixes (collective memory), ticket conversations with decision traces, runbooks (artifacts), the AMP Postgres database | all agents | curator (memory, knowledge, artifacts); every agent writes its own conversation turns |
| `fixforward-staging` | Fix candidates waiting for human review | reviewer, curator | curator |
| `fixforward-billing` | Synthetic billing records | billing specialist, curator | curator |

The AMP cluster is created with `amp_cluster_create` against the shared datapack; Meko uses the
datapack id as the cluster's storage pool, so the Postgres database belongs to the same datapack
as the memories and conversations it describes.

## Feature map

| Meko feature | Tool(s) | Where in the code | What it does in FixForward | Where to see it in the portal |
|---|---|---|---|---|
| Conversations | `conversation_create`, `conversation_add_message` (with `reasoning`, `plan`, `metadata`) | `pipeline.process_ticket`, `agents.triage`, `agents.specialist`, `agents.curate` | One conversation per ticket; triage, specialist and curator each add a turn with their reasoning and plan | Datapack → Conversations → Decision trace |
| Context search | `context_search` | `agents.retrieve` | One call searches memory, knowledge and past conversations; `match_quality` and `agent_hint` are shown to the agent | Self-learning tab (searches are logged) |
| Memory | `memory_add`, `memory_update`, `memory_delete_by_id` | `agents.curate`, `agents.record_outcome` | Approved fixes become memories; candidates are staged and deleted after review; reopened fixes are marked `SUPERSEDED` | Datapack → Memories |
| Learning (promotion) | `memory_promote` | `agents.record_outcome` | A fix reused successfully 3 times with no reopen graduates to collective memory | Datapack → Learnings |
| Knowledge | `knowledgebase_upload_document`, `knowledgebase_document_status`, `knowledgebase_search` | `fixforward/kb.py`, `scripts/setup_meko.py`, `fixforward/gaps.py`, `agents.specialist` | Product docs and billing records are indexed; gap articles are added after approval | Datapack → Knowledge |
| Artifacts | `artifact_put`, `artifact_get` | `agents.curate`, `agents.specialist` | Each approved fix has a runbook artifact; the specialist that reuses the fix reads it whole | Datapack → Artifacts |
| Decision traces and token accounting | `conversation_add_message.reasoning`, `track_token_usage` | `agents.Env.track` | Every LLM call is attributed to the ticket's conversation | Observe (Langfuse) |
| Self-learning | `selflearning_status`, `selflearning_shortfalls`, `selflearning_verify` | `fixforward/gaps.py` | Weak searches become gap articles; after approval and indexing the weak search is replayed | Self-learning tab |
| Postgres inside the context | `amp_cluster_create`, `amp_compute_list` | `scripts/setup_meko.py`, `fixforward/store.py` | Tickets, steps, fix outcomes, review decisions and gaps; fix success rates re-rank Meko results (`fixforward/rerank.py`) | AMP databases in the datapack |
| Datapacks | `datapack_create`, `datapack_search`, `datapack_update` | `scripts/setup_meko.py` | Shared / staging / billing separation | Datapacks list |

<p>Table 1. Meko features, code paths and portal views</p>

## What it looks like in the portal

All screenshots come from the benchmark datapack (`fixforward-shared`); the account e-mail and name are blurred.

| | |
|---|---|
| ![Decision trace of the billing specialist on ticket T-009](img/portal-trace-billing-T009.png) | ![Execution trace with the agent's token record, artifact read and memory write](img/portal-exec-trace-T009.png) |
| **Conversations → Decision trace.** The billing specialist's turn on T-009, with its reasoning, plan and model calls. | **View execution trace.** 24 spans: `artifact_get` of the runbook, the `billing-specialist.diagnose` token record from `track_token_usage`, the conversation turn and Meko's memory write. |
| ![Memory summary with approved fixes](img/portal-memories.png) | ![Collective memory with graduated fixes](img/portal-collective-memory.png) |
| **Memories.** Approved `[FIX …]` memories written by the curator, with symptoms, cause, steps and runbook hash. | **Collective memory.** Fixes that held up three times and were promoted with `memory_promote`. |
| ![Self-learning tab](img/portal-selflearning.png) | ![Datapack overview with context efficiency](img/portal-overview.png) |
| **Self-learning.** Search quality over the benchmark; the weak searches here fed the gap loop. | **Overview.** Context efficiency measured by Meko itself: about 5.5k tokens sent per query against a 130k baseline. |

<p>Table 2. Meko portal views of FixForward's datapack</p>

The dashboard shows the same story live: the review queue where a person approves a fix ([screenshot](img/dashboard-review.png)) and the trace card that names the reused fix, the agent that learned it, the ticket and the Meko memory id ([screenshot](img/dashboard-reuse.png)).

## Meko behaviour observed while building (Meko Cloud MCP server 3.2.4, December 2026)

- Every tool except `conversation_create` requires a `conversation_id`.
- Some tools reject an `agent_id` argument (datapack, AMP, project and self-learning tools, `track_token_usage`); the client leaves it out for those.
- `memory_add.metadata` must be a JSON string, not an object.
- A promoted memory moves to the datapack's shared knowledge and `memory_update` then fails with `memory_is_promoted`. FixForward therefore demotes graduated fixes in Postgres (weight 0 in re-ranking) and records the replacement fix, and only edits memories that have not graduated.
- AMP shows a generated password only once; the setup script sets its own password instead.
- The Free plan allows one 0.5 vCPU AMP endpoint, so branches cannot have their own compute at the same time.
- Meko extracts durable facts from saved conversation turns into the memory of the agent that wrote the turn. FixForward treats those as unreviewed: only `[FIX …]` memories written by the curator count as shared fixes in retrieval, so extraction cannot bypass human review.
- Promoted (graduated) memories become knowledge chunks that `knowledgebase_delete_document` cannot remove. Fix ids carry a run tag, and retrieval ignores fixes that do not belong to the current run, so benchmark runs do not leak into each other.
- `context_search` returns knowledge passages in `chunk_text` and conversation hits with `conversation_id` and `rerank_score`.
