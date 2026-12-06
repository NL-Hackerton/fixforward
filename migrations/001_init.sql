-- FixForward operational tables. They live in the AMP Postgres database inside the
-- shared Meko datapack (or any Postgres given by DATABASE_URL).

CREATE TABLE IF NOT EXISTS runs (
    id           TEXT PRIMARY KEY,
    mode         TEXT NOT NULL CHECK (mode IN ('baseline', 'meko', 'replay')),
    backend      TEXT NOT NULL,
    model        TEXT NOT NULL,
    options      JSONB NOT NULL DEFAULT '{}'::jsonb,
    started_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    finished_at  TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS tickets (
    run_id           TEXT NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
    id               TEXT NOT NULL,
    seq              INT NOT NULL,
    lang             TEXT NOT NULL,
    segment          TEXT NOT NULL,
    customer         TEXT NOT NULL,
    subject          TEXT NOT NULL,
    body             TEXT NOT NULL,
    true_root_cause  TEXT,
    status           TEXT NOT NULL DEFAULT 'new',
    predicted_root_cause TEXT,
    reused_fix_id    TEXT,
    reply            TEXT,
    conversation_id  TEXT,
    updated_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (run_id, id)
);

CREATE TABLE IF NOT EXISTS steps (
    id             BIGSERIAL PRIMARY KEY,
    run_id         TEXT NOT NULL,
    ticket_id      TEXT,
    agent          TEXT NOT NULL,
    kind           TEXT NOT NULL,
    detail         JSONB NOT NULL DEFAULT '{}'::jsonb,
    input_tokens   INT NOT NULL DEFAULT 0,
    output_tokens  INT NOT NULL DEFAULT 0,
    latency_ms     INT NOT NULL DEFAULT 0,
    meko_tool      TEXT,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS steps_run_ticket ON steps (run_id, ticket_id);

CREATE TABLE IF NOT EXISTS fixes (
    id              TEXT PRIMARY KEY,
    run_id          TEXT NOT NULL,
    memory_id       TEXT,
    root_cause      TEXT NOT NULL,
    summary         TEXT NOT NULL,
    runbook_hash    TEXT,
    source_agent    TEXT NOT NULL,
    source_ticket   TEXT NOT NULL,
    status          TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'superseded')),
    superseded_by   TEXT,
    reuse_count     INT NOT NULL DEFAULT 0,
    success_count   INT NOT NULL DEFAULT 0,
    reopen_count    INT NOT NULL DEFAULT 0,
    graduated_at    TIMESTAMPTZ,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS fixes_run_memory ON fixes (run_id, memory_id);

CREATE TABLE IF NOT EXISTS fix_candidates (
    id              TEXT PRIMARY KEY,
    run_id          TEXT NOT NULL,
    ticket_id       TEXT NOT NULL,
    proposed_by     TEXT NOT NULL,
    root_cause      TEXT NOT NULL,
    summary         TEXT NOT NULL,
    steps           JSONB NOT NULL DEFAULT '[]'::jsonb,
    staging_memory_id TEXT,
    decision        TEXT NOT NULL DEFAULT 'pending' CHECK (decision IN ('pending', 'approved', 'rejected', 'edited')),
    reviewer        TEXT,
    reviewer_note   TEXT,
    decided_at      TIMESTAMPTZ,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS kb_gaps (
    id              BIGSERIAL PRIMARY KEY,
    run_id          TEXT NOT NULL,
    query           TEXT NOT NULL,
    band            TEXT,
    todo_id         TEXT,
    log_id          TEXT,
    doc_key         TEXT,
    doc_title       TEXT,
    decision        TEXT NOT NULL DEFAULT 'pending',
    verify_outcome  TEXT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS schema_migrations (
    name        TEXT PRIMARY KEY,
    applied_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
