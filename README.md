# FixForward

[![tests](https://github.com/NL-Hackerton/fixforward/actions/workflows/test.yml/badge.svg)](https://github.com/NL-Hackerton/fixforward/actions/workflows/test.yml)

**Support agents that never solve the same problem twice.** When an agent fixes a ticket and a person approves the fix, it becomes shared [Meko](https://mekodata.ai) memory that every agent checks first. Fixes that stop working are demoted, and searches that come back weak are turned into knowledge articles and replayed.

ContextCon · Theme 02 *Never Solve It Twice* · Demo video (3 min): https://youtu.be/hYxYQ59Pc44

| On repeat tickets (2 runs × 80 synthetic tickets) | Baseline: full docs in every prompt | FixForward + Meko |
|---|---|---|
| Input tokens per ticket | 34,864 | **6,471 (−81%)** |
| Model calls per ticket | 3.54 | **2.77 (−22%)** |
| Accuracy (root cause) | 100% | **100%** |
| Answer quality, independent judge (1–5) | 4.79 | 4.71 |
| Time to answer | 14.4 s | 17.0 s (+18%, Meko network round trips) |

| Also measured | Result |
|---|---|
| Knowledge base grows from 12 to 60 documents (both modes rerun) | baseline 102k input tokens per repeat ticket, FixForward 5.2k (**−95%**) |
| Approved fix memory vs Meko retrieval alone | **−26%** model calls, **−17%** time to answer on repeat tickets |
| Three injected wrong diagnoses | stored by "save every answer": **3**; stored by FixForward's review gate: **0** |
| 40 real duplicate issues from public GitHub projects | right original named **78%** vs 45%, with **83%** fewer tokens; original in Meko's top 3: **92%** |
| Meko self-learning gap closed | `selflearning_verify` → **improved** |

Full method, tables, ablations and limits: [docs/results.md](docs/results.md).

## Why

Repeat contacts are expensive: in an analysis of 33.4 million support conversations, 20.7% of email/ticket conversations were repeat contacts, and customers who had to come back rated the interaction 11.2% lower ([Level AI, 2026](https://thelevel.ai/blog/conversation-lab-repeat-contact-satisfaction), a vendor study). AI support agents add to the problem when each agent, or each new session, starts from zero. FixForward gives a support team one governed memory: the fix one agent found yesterday is the first thing every agent checks today, and only fixes a person approved get there.

## How it works

```mermaid
flowchart LR
  T[Ticket] --> TR[Triage]
  TR -->|context_search| S[(fixforward-shared<br/>memory · knowledge · conversations<br/>artifacts · AMP Postgres)]
  TR --> SP[Billing / API specialist]
  SP -->|context_search · artifact_get| S
  SP -->|knowledgebase_search| B[(fixforward-billing)]
  SP -->|new fix| C[Curator]
  C -->|candidate| ST[(fixforward-staging)]
  ST --> R[Reviewer: a person]
  R -->|approve| C
  C -->|memory_add · artifact_put| S
  C -->|reuse outcome| PG[(Postgres: fix success / reopen)]
  PG -->|re-rank| SP
  C -->|3 clean reuses: memory_promote| S
  G[Gap finder] -->|selflearning_status / shortfalls| S
  G -->|draft article| R
  R -->|approve: upload, then selflearning_verify| S
```

- **Triage** searches Meko once. If a fix that has already held up matches strongly, it skips the routing model call (fast lane).
- **Specialists** see the best remembered fixes, re-ranked by Meko relevance × the fix's success rate stored in Postgres. They run the fix's verification tool before reusing it, read its runbook artifact, and fall back to a full diagnosis when the evidence does not match.
- **Curator** is the only agent that writes shared context. New fixes wait in a separate *staging* datapack that no support agent searches; approved fixes become memories with a runbook artifact; fixes that hold up three times graduate to collective memory with `memory_promote`; reopened fixes are demoted.
- **Reviewer** is a person in the dashboard (approve, edit, reject). The benchmark uses a supervisor simulator.
- **Gap finder** reads Meko's self-learning shortfalls, drafts an article from approved fixes, asks for approval, uploads it and replays the weak search with `selflearning_verify`.
- **Billing records** live in a third datapack only the billing specialist and the curator may read (enforced per agent in `fixforward/policy.py`).

Every turn is saved as a Meko conversation with `reasoning` and `plan`, and every model call is attributed with `track_token_usage`, so each answer can be traced in the Meko portal (Conversations → Decision trace, Observe). The dashboard shows the same trace live, including where a reused fix came from: which agent learned it, on which ticket, as which Meko memory.

## How it uses Meko

| Meko feature | Used for |
|---|---|
| Conversations + decision traces | one conversation per agent and ticket, with reasoning, plan and token usage |
| `context_search` | one search over memory, knowledge and this run's past conversations |
| Memory | approved fixes; staged candidates in a quarantine datapack |
| Learnings / collective memory | `memory_promote` after three clean reuses |
| Knowledge base | product docs, billing records, approved gap articles |
| Artifacts | runbook per fix, read whole by the next agent |
| Self-learning | weak searches → approved article → `selflearning_verify` |
| AMP Postgres in the datapack | tickets, steps, fix outcomes; outcomes re-rank Meko results |
| Datapacks | shared / staging / billing separation |

Code paths, portal views and the Meko behaviour we ran into: [docs/meko-usage.md](docs/meko-usage.md). Architecture and design decisions: [docs/architecture.md](docs/architecture.md).

## Quick start

Requirements: Python 3.12 with [uv](https://docs.astral.sh/uv/), a free [Meko Cloud](https://cloud.mekodata.ai/signup) account (Settings → API Keys), and any OpenAI-compatible LLM endpoint.

```bash
git clone https://github.com/NL-Hackerton/fixforward.git && cd fixforward
make install                 # creates .venv and installs the package with test extras (versions pinned in pyproject.toml, uv.lock)
cp .env.example .env         # add MEKO_API_KEY and the LLM endpoint
make setup                   # generate the data, create 3 datapacks, upload docs and billing records
make setup-amp               # optional: AMP Postgres inside the shared datapack (else runs keep state in memory)
make demo                    # dashboard on http://localhost:8000: run tickets, approve fixes, watch reuse
make bench TICKETS=16        # baseline vs Meko on the first 16 tickets, writes results/
make test                    # 31 unit tests, no network (what the CI badge runs; Meko Cloud paths are covered by the benchmarks)
```

FixForward was built and measured on Meko Cloud. The client also speaks to the open-source local Meko server (`MEKO_BACKEND=local`), but that server needs its context engine built before memories and knowledge work, and it does not register the self-learning, AMP and token-usage tools; without a Meko account, `make test` runs offline and the baseline mode needs only an LLM key.

Other commands: `python scripts/replay_github.py` (real-world replay, needs `gh` logged in), `python -m fixforward.gaps --from results/<run>` (self-learning loop), `python -m fixforward.evaluate results/<run>` (answer-quality judge), `python scripts/reset_memory.py` (clear memories between runs). A full 80-ticket run uses about 120 of the Free plan's 1,000 lifetime context searches; `fixforward/meko.py` meters the Free-plan quotas and stops at 80%.

## Repository

```text
fixforward/        agents, pipeline, Meko client, policy, store, re-ranking, self-learning loop, dashboard
data/generate.py   deterministic generator: product docs, 80 tickets, diagnostic tool outputs
scripts/           setup, real-world replay, results, memory reset
migrations/        Postgres schema
results/           benchmark outputs used in docs/results.md
docs/              architecture, Meko usage, results
video/             demo video source (Remotion)
tests/             unit tests with an in-memory Meko and a rule-based model
```

## Third-party and data

See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). All support data is synthetic and generated by `data/generate.py`. The real-world replay downloads public GitHub issues at run time; no issue text is stored here. The benchmark used DeepSeek V4.1 Flash for the agents and GLM-5.3 Flash as the answer judge, through an OpenAI-compatible endpoint. This project was built with AI coding assistance.

## License

Apache-2.0
