import React from "react";
import { AbsoluteFill, Img, staticFile, useCurrentFrame } from "remotion";

const BG = "#0b1020";
const PANEL = "#121a33";
const BORDER = "#26304d";
const FG = "#e8ecf8";
const MUTED = "#8b95b5";
const GREEN = "#3ccf91";
const RED = "#ff6b6b";
const BLUE = "#7c9cff";

const font: React.CSSProperties = { fontFamily: "Inter, 'Helvetica Neue', Arial, sans-serif", color: FG };

const Slide: React.FC<{ n: number; kicker: string; title: string; children?: React.ReactNode }> = ({ n, kicker, title, children }) => (
  <AbsoluteFill style={{ ...font, background: BG, padding: "70px 90px" }}>
    <div style={{ color: BLUE, fontSize: 26, fontWeight: 700, letterSpacing: 1 }}>{kicker}</div>
    <div style={{ fontSize: 56, fontWeight: 800, marginTop: 10, lineHeight: 1.15 }}>{title}</div>
    <div style={{ flex: 1, marginTop: 40, display: "flex", flexDirection: "column" }}>{children}</div>
    <div style={{ position: "absolute", bottom: 34, left: 90, right: 90, display: "flex", justifyContent: "space-between", color: MUTED, fontSize: 20 }}>
      <span>FixForward · ContextCon: Remember Everything · Theme 02</span>
      <span>{n} / {SLIDES.length}</span>
    </div>
  </AbsoluteFill>
);

const Bullets: React.FC<{ items: React.ReactNode[]; size?: number }> = ({ items, size = 32 }) => (
  <div style={{ display: "flex", flexDirection: "column", gap: 22 }}>
    {items.map((t, i) => (
      <div key={i} style={{ display: "flex", gap: 18, fontSize: size, lineHeight: 1.35 }}>
        <span style={{ color: BLUE, fontWeight: 800 }}>›</span>
        <span>{t}</span>
      </div>
    ))}
  </div>
);

const Stat: React.FC<{ value: string; label: string; color?: string }> = ({ value, label, color = GREEN }) => (
  <div style={{ background: PANEL, border: `1px solid ${BORDER}`, borderRadius: 16, padding: "26px 30px", flex: 1 }}>
    <div style={{ fontSize: 64, fontWeight: 800, color }}>{value}</div>
    <div style={{ fontSize: 24, color: MUTED, marginTop: 8, lineHeight: 1.35 }}>{label}</div>
  </div>
);

const Shot: React.FC<{ src: string; height: number }> = ({ src, height }) => (
  <Img src={staticFile(src)} style={{ height, width: "auto", borderRadius: 12, border: `1px solid ${BORDER}`, boxShadow: "0 16px 50px rgba(0,0,0,0.5)" }} />
);

const Flow: React.FC = () => {
  const steps: [string, string][] = [
    ["Triage", "routes the ticket, reads shared memory"],
    ["Specialist", "Meko context_search, re-ranked by fix success rate"],
    ["Review", "a person approves new fixes in a staging datapack"],
    ["Curator", "the only writer: fix memory + runbook artifact"],
    ["Next agent", "finds the fix, verifies it with one call, answers"],
  ];
  return (
    <div style={{ display: "flex", alignItems: "stretch", gap: 14 }}>
      {steps.map(([t, s], i) => (
        <React.Fragment key={t}>
          <div style={{ flex: 1, background: PANEL, border: `1px solid ${i === 2 ? GREEN : BORDER}`, borderRadius: 14, padding: "20px 22px" }}>
            <div style={{ fontSize: 30, fontWeight: 800, color: i === 2 ? GREEN : FG }}>{t}</div>
            <div style={{ fontSize: 22, color: MUTED, marginTop: 8, lineHeight: 1.35 }}>{s}</div>
          </div>
          {i < steps.length - 1 ? <div style={{ alignSelf: "center", color: BLUE, fontSize: 36, fontWeight: 800 }}>→</div> : null}
        </React.Fragment>
      ))}
    </div>
  );
};

const Table: React.FC<{ head: string[]; rows: (string | React.ReactNode)[][]; size?: number }> = ({ head, rows, size = 26 }) => (
  <table style={{ borderCollapse: "collapse", width: "100%", fontSize: size }}>
    <thead>
      <tr>{head.map((h) => <th key={h} style={{ textAlign: "left", color: MUTED, fontWeight: 600, padding: "10px 14px", borderBottom: `2px solid ${BORDER}` }}>{h}</th>)}</tr>
    </thead>
    <tbody>
      {rows.map((r, i) => (
        <tr key={i}>{r.map((c, j) => <td key={j} style={{ padding: "12px 14px", borderBottom: `1px solid ${BORDER}`, fontWeight: j === 0 ? 600 : 400 }}>{c}</td>)}</tr>
      ))}
    </tbody>
  </table>
);

const g = (s: string) => <span style={{ color: GREEN, fontWeight: 700 }}>{s}</span>;
const r = (s: string) => <span style={{ color: RED, fontWeight: 700 }}>{s}</span>;

const SLIDES: React.FC<{ n: number }>[] = [
  ({ n }) => (
    <AbsoluteFill style={{ ...font, background: BG, padding: 110, justifyContent: "center" }}>
      <div style={{ color: BLUE, fontSize: 30, fontWeight: 700 }}>ContextCon: Remember Everything · Theme 02 · Never Solve It Twice</div>
      <div style={{ fontSize: 110, fontWeight: 800, marginTop: 20 }}>FixForward</div>
      <div style={{ fontSize: 46, marginTop: 16, maxWidth: 1500, lineHeight: 1.25 }}>Support agents that never solve the same problem twice: approved fixes become shared Meko memory.</div>
      <div style={{ display: "flex", gap: 24, marginTop: 70, maxWidth: 1500 }}>
        <Stat value="−81%" label="input tokens on repeat tickets, same 100% accuracy" />
        <Stat value="0 vs 3" label="injected wrong fixes stored, with vs without review" />
        <Stat value="78% vs 45%" label="right original named on 40 real GitHub duplicates" />
      </div>
      <div style={{ position: "absolute", bottom: 50, left: 110, color: MUTED, fontSize: 24 }}>github.com/NL-Hackerton/fixforward · youtu.be/hYxYQ59Pc44 · slide {n} / {SLIDES.length}</div>
    </AbsoluteFill>
  ),
  ({ n }) => (
    <Slide n={n} kicker="Problem" title="Support teams solve the same problem again and again">
      <div style={{ display: "flex", gap: 24 }}>
        <Stat value="20.7%" color={RED} label="of e-mail and ticket conversations are repeat contacts (Level AI study of 33.4M conversations, vendor research)" />
        <Stat value="0" color={RED} label="memory shared between support agents: each one starts from the product docs and rediscovers the cause" />
      </div>
      <div style={{ marginTop: 44 }}>
        <Bullets items={[
          "Stuffing the whole documentation into every prompt is expensive and grows with the knowledge base.",
          "Letting every agent write to a shared memory spreads wrong fixes: one bad answer is reused everywhere.",
          "Theme 02 asks for agents that learn once, share the fix, and can show why they reused it.",
        ]} />
      </div>
    </Slide>
  ),
  ({ n }) => (
    <Slide n={n} kicker="Solution" title="Governed shared memory: a fix is learned once and reused by every agent">
      <Flow />
      <div style={{ display: "flex", gap: 40, marginTop: 40, alignItems: "flex-start" }}>
        <Shot src="shots/scenes/reuse-card.png" height={500} />
        <div style={{ flex: 1 }}>
          <Bullets size={28} items={[
            <>The trace card names the reused fix, the agent that learned it, the ticket and the Meko memory id.</>,
            <>Fixes that hold up three times graduate to collective memory with {g("memory_promote")}; a failing fix is demoted.</>,
            <>Weak searches from Meko's self-learning tab become approved knowledge articles, confirmed by {g("selflearning_verify")}.</>,
          ]} />
        </div>
      </div>
    </Slide>
  ),
  ({ n }) => (
    <Slide n={n} kicker="Architecture" title="One Meko context, three datapacks, one writer">
      <div style={{ display: "flex", gap: 28 }}>
        {[
          ["fixforward-shared", "Product docs (knowledge base), approved fix memories, runbook artifacts, conversations with decision traces, AMP Postgres with fix outcomes", GREEN],
          ["fixforward-staging", "Candidate fixes waiting for a person. Agents cannot read it, so an unapproved answer never reaches another ticket", BLUE],
          ["fixforward-billing", "Billing-only material, readable by the billing specialist and the curator only (per-agent allow list)", BLUE],
        ].map(([t, s, c]) => (
          <div key={t as string} style={{ flex: 1, background: PANEL, border: `1px solid ${c}`, borderRadius: 16, padding: 28 }}>
            <div style={{ fontSize: 32, fontWeight: 800, color: c as string, fontFamily: "Menlo, monospace" }}>{t}</div>
            <div style={{ fontSize: 25, color: FG, marginTop: 14, lineHeight: 1.4 }}>{s}</div>
          </div>
        ))}
      </div>
      <div style={{ marginTop: 40 }}>
        <Bullets size={30} items={[
          "Agents: triage, API specialist, billing specialist, curator; a person reviews new fixes in the dashboard.",
          "Ranking: Meko relevance × fix success rate (Laplace-smoothed outcomes stored in AMP Postgres).",
          "Python 3.12, a small JSON-RPC MCP client, FastAPI dashboard with live trace and review queue, 31 offline tests, CI.",
        ]} />
      </div>
    </Slide>
  ),
  ({ n }) => (
    <Slide n={n} kicker="Meko at the core" title="Every Meko surface the theme lists is on the main path">
      <Table size={25} head={["Meko feature", "Tools", "How FixForward uses it"]} rows={[
        ["Conversations, decision traces", "conversation_create, conversation_add_message", "every agent turn with reasoning and plan"],
        ["Token usage", "track_token_usage", "per-agent model calls and tokens in the trace"],
        ["Context search", "context_search", "one call returns fix memories and doc passages"],
        ["Memory", "memory_add / update / delete_by_id / promote", "curator writes, demotes and graduates fixes"],
        ["Knowledge base", "knowledgebase_upload_document / search", "product docs and approved gap articles"],
        ["Artifacts", "artifact_put, artifact_get", "versioned runbook per fix, read before acting"],
        ["Self-learning", "selflearning_status / shortfalls / verify", "weak searches → approved articles → verified"],
        ["AMP Postgres, datapacks", "amp_cluster_create, datapack_create / update", "fix outcomes for re-ranking; three-way isolation"],
      ]} />
    </Slide>
  ),
  ({ n }) => (
    <Slide n={n} kicker="Decision traces" title="Each answer can be traced in the Meko portal">
      <div style={{ display: "flex", gap: 30, alignItems: "flex-start" }}>
        <Shot src="shots/portal-safe/trace-billing-T009.png" height={720} />
        <div style={{ flex: 1 }}>
          <Bullets size={28} items={[
            "Conversations → Decision trace: the billing specialist's reasoning, plan and model calls on ticket T-009.",
            "The execution trace shows the runbook read (artifact_get), the token record and the memory write.",
            "Collective memory holds the fixes that graduated after three clean reuses.",
            "Account details in all screenshots are blurred.",
          ]} />
        </div>
      </div>
    </Slide>
  ),
  ({ n }) => (
    <Slide n={n} kicker="Measured" title="Baseline (full docs in every prompt) vs FixForward + Meko">
      <Table size={27} head={["Metric (80 synthetic tickets, 2 runs per mode)", "Baseline", "FixForward + Meko", "Change"]} rows={[
        ["Input tokens per repeat ticket", "34,864", "6,471", g("−81%")],
        ["Model calls per repeat ticket", "3.54", "2.77", g("−22%")],
        ["Accuracy on repeat tickets", "100%", "100%", "same"],
        ["Input tokens, 60-document knowledge base (1 run)", "102,202", "5,219", g("−95%")],
        ["Real GitHub duplicates: right original named (40 pairs)", "45%", "78%", g("+33 pts")],
        ["Diagnostic tool calls per repeat ticket", "1.23", "1.66", r("+35%")],
        ["Time to answer a repeat ticket", "14.4 s", "17.0 s", r("+18%")],
      ]} />
      <div style={{ fontSize: 24, color: MUTED, marginTop: 26, lineHeight: 1.4 }}>Agents: DeepSeek V4.1 Flash; answer-quality judge: GLM-5.3 Flash (baseline 4.79, FixForward 4.71 of 5). Every Meko call is a network round trip, so answers take about 2.6 s longer; the gap narrows from 4.1 s to 2.0 s as the knowledge base grows from 12 to 60 documents. Method and raw results: docs/results.md.</div>
    </Slide>
  ),
  ({ n }) => (
    <Slide n={n} kicker="Governance and learning" title="Review keeps wrong fixes out; the loop closes its own gaps">
      <div style={{ display: "flex", gap: 24 }}>
        <Stat value="0 vs 3" label="injected wrong fixes stored in shared memory, review gate vs saving every answer" />
        <Stat value="−26%" label="model calls on repeat tickets vs Meko retrieval without fix memory (time −17%)" />
        <Stat value="improved" label="selflearning_verify result after a weak search became an approved article" />
      </div>
      <div style={{ marginTop: 44 }}>
        <Bullets size={30} items={[
          "Only the curator writes to shared memory; candidates wait in a staging datapack the agents cannot read.",
          "Reuse is verified with one diagnostic call before answering; a fix that fails is demoted and re-ranked down.",
          "Limits we report: synthetic tickets, a simulated reviewer, one model family, 2 runs per mode.",
        ]} />
      </div>
    </Slide>
  ),
  ({ n }) => (
    <Slide n={n} kicker="Try it" title="Run it yourself">
      <div style={{ background: PANEL, border: `1px solid ${BORDER}`, borderRadius: 16, padding: "28px 34px", fontFamily: "Menlo, monospace", fontSize: 30, lineHeight: 1.6 }}>
        <div>git clone https://github.com/NL-Hackerton/fixforward.git && cd fixforward</div>
        <div>make install && make test<span style={{ color: MUTED }}>      # 31 offline tests</span></div>
        <div>cp .env.example .env<span style={{ color: MUTED }}>         # Meko API key + LLM key</span></div>
        <div>make setup && make demo<span style={{ color: MUTED }}>      # datapacks, docs, dashboard</span></div>
      </div>
      <div style={{ marginTop: 44 }}>
        <Bullets size={30} items={[
          "Demo video (3 min): youtu.be/hYxYQ59Pc44",
          "Code (Apache-2.0): github.com/NL-Hackerton/fixforward",
          "Docs: architecture, Meko usage, results with method and limits",
        ]} />
      </div>
    </Slide>
  ),
];

export const Deck: React.FC = () => {
  const frame = useCurrentFrame();
  const S = SLIDES[Math.min(frame, SLIDES.length - 1)];
  return <S n={Math.min(frame, SLIDES.length - 1) + 1} />;
};

export const DECK_SLIDES = SLIDES.length;
