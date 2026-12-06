import React from "react";
import {
  AbsoluteFill,
  Audio,
  Composition,
  Img,
  Sequence,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { timeline, Scene } from "./timeline";
import { Deck, DECK_SLIDES } from "./Deck";

const FPS = 30;
const BG = "#0b1020";
const FG = "#e8ecf8";
const MUTED = "#8b95b5";
const GREEN = "#3ccf91";
const RED = "#ff6b6b";
const BLUE = "#7c9cff";

const font: React.CSSProperties = { fontFamily: "Inter, 'Helvetica Neue', Arial, sans-serif", color: FG };

const Caption: React.FC<{ lines: string[]; seconds: number }> = ({ lines, seconds }) => {
  const frame = useCurrentFrame();
  const total = lines.reduce((a, l) => a + l.length, 0) || 1;
  const t = frame / (seconds * FPS);
  let acc = 0;
  let idx = lines.length - 1;
  for (let i = 0; i < lines.length; i++) {
    acc += lines[i].length / total;
    if (t < acc) { idx = i; break; }
  }
  return (
    <div style={{ position: "absolute", bottom: 48, left: 0, right: 0, display: "flex", justifyContent: "center" }}>
      <div style={{ ...font, background: "rgba(0,0,0,0.62)", padding: "10px 22px", borderRadius: 10, fontSize: 30, maxWidth: 1500, textAlign: "center", lineHeight: 1.3 }}>
        {lines[idx]}
      </div>
    </div>
  );
};

const FadeIn: React.FC<{ delay?: number; children: React.ReactNode; style?: React.CSSProperties }> = ({ delay = 0, children, style }) => {
  const frame = useCurrentFrame();
  const o = interpolate(frame - delay, [0, 12], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const y = interpolate(frame - delay, [0, 12], [18, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return <div style={{ opacity: o, transform: `translateY(${y}px)`, ...style }}>{children}</div>;
};

const Title: React.FC<{ scene: Scene }> = ({ scene }) => (
  <AbsoluteFill style={{ ...font, background: BG, padding: 110, justifyContent: "center" }}>
    <FadeIn><div style={{ fontSize: 34, color: BLUE, fontWeight: 700, letterSpacing: 1 }}>{scene.kicker}</div></FadeIn>
    <FadeIn delay={8}><div style={{ fontSize: 78, fontWeight: 800, lineHeight: 1.1, marginTop: 18, maxWidth: 1500 }}>{scene.title}</div></FadeIn>
    <div style={{ display: "flex", gap: 36, marginTop: 60 }}>
      {(scene.stats || []).map((s, i) => (
        <FadeIn key={i} delay={30 + i * 18} style={{ border: `2px solid ${i % 2 ? GREEN : RED}`, borderRadius: 18, padding: "24px 32px", minWidth: 330 }}>
          <div style={{ fontSize: 68, fontWeight: 800, color: i % 2 ? GREEN : RED }}>{s.value}</div>
          <div style={{ fontSize: 26, color: MUTED, marginTop: 6, maxWidth: 420 }}>{s.label}</div>
        </FadeIn>
      ))}
    </div>
    {scene.source ? <div style={{ position: "absolute", top: 40, right: 60, fontSize: 20, color: MUTED }}>{scene.source}</div> : null}
  </AbsoluteFill>
);

const Box: React.FC<{ x: number; y: number; w: number; h: number; label: string; sub?: string; color: string; delay: number }> = ({ x, y, w, h, label, sub, color, delay }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const s = spring({ frame: frame - delay, fps, config: { damping: 14 } });
  return (
    <div style={{ position: "absolute", left: x, top: y, width: w, height: h, transform: `scale(${s})`, border: `3px solid ${color}`, borderRadius: 16, background: "rgba(255,255,255,0.03)", display: "flex", flexDirection: "column", justifyContent: "center", alignItems: "center", ...font }}>
      <div style={{ fontSize: 30, fontWeight: 700 }}>{label}</div>
      {sub ? <div style={{ fontSize: 20, color: MUTED, marginTop: 6, textAlign: "center", padding: "0 14px" }}>{sub}</div> : null}
    </div>
  );
};

const Architecture: React.FC<{ scene: Scene }> = ({ scene }) => (
  <AbsoluteFill style={{ background: BG }}>
    <div style={{ ...font, position: "absolute", top: 50, left: 80, fontSize: 44, fontWeight: 800 }}>{scene.title}</div>
    <Box x={80} y={200} w={300} h={110} label="Triage" sub="routes · context_search" color="#b48cff" delay={5} />
    <Box x={80} y={350} w={300} h={110} label="API specialist" sub="diagnoses · reuses fixes" color={BLUE} delay={12} />
    <Box x={80} y={500} w={300} h={110} label="Billing specialist" sub="diagnoses · reuses fixes" color="#56c2e6" delay={19} />
    <Box x={80} y={650} w={300} h={110} label="Curator" sub="the only writer" color={GREEN} delay={26} />
    <Box x={80} y={800} w={300} h={110} label="Reviewer (human)" sub="approves · edits · rejects" color="#f5b84b" delay={33} />
    <Box x={620} y={230} w={680} h={420} label="fixforward-shared datapack" sub="conversations + decision traces · memory · learnings · knowledge · artifacts · AMP Postgres" color={GREEN} delay={45} />
    <Box x={620} y={700} w={320} h={180} label="staging" sub="unreviewed candidates (quarantine)" color="#f5b84b" delay={58} />
    <Box x={980} y={700} w={320} h={180} label="billing" sub="billing specialist + curator only" color="#56c2e6" delay={66} />
    <Box x={1420} y={300} w={420} h={280} label="Postgres (AMP)" sub="tickets · steps · fix outcomes → re-rank Meko results" color={BLUE} delay={80} />
    <Caption lines={scene.captions} seconds={scene.seconds} />
  </AbsoluteFill>
);

const Screens: React.FC<{ scene: Scene }> = ({ scene }) => {
  const frame = useCurrentFrame();
  const shots = scene.shots || [];
  const per = (scene.seconds * FPS) / Math.max(1, shots.length);
  return (
    <AbsoluteFill style={{ background: BG }}>
      {shots.map((src, i) => {
        const local = frame - i * per;
        const o = interpolate(local, [-8, 0, per - 8, per], [0, 1, 1, i === shots.length - 1 ? 1 : 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
        const z = interpolate(local, [0, per], [1.0, 1.04], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
        return (
          <AbsoluteFill key={i} style={{ opacity: o, justifyContent: "center", alignItems: "center" }}>
            <Img src={staticFile(src)} style={{ maxWidth: 1840, maxHeight: 960, width: "auto", height: "auto", objectFit: "contain", transform: `scale(${z})`, borderRadius: 14, boxShadow: "0 20px 60px rgba(0,0,0,0.5)", border: "1px solid #26304d" }} />
          </AbsoluteFill>
        );
      })}
      {scene.badge ? <div style={{ ...font, position: "absolute", top: 34, left: 60, background: BLUE, color: BG, fontWeight: 800, fontSize: 26, padding: "6px 16px", borderRadius: 8 }}>{scene.badge}</div> : null}
      <Caption lines={scene.captions} seconds={scene.seconds} />
    </AbsoluteFill>
  );
};

const Bars: React.FC<{ scene: Scene }> = ({ scene }) => {
  const frame = useCurrentFrame();
  const rows = scene.bars || [];
  return (
    <AbsoluteFill style={{ ...font, background: BG, padding: 80 }}>
      <div style={{ fontSize: 46, fontWeight: 800 }}>{scene.title}</div>
      {scene.subtitle ? <div style={{ fontSize: 24, color: MUTED, marginTop: 8 }}>{scene.subtitle}</div> : null}
      <div style={{ marginTop: 50 }}>
        {rows.map((r, i) => {
          const grow = interpolate(frame - i * 10, [0, 25], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
          const max = Math.max(r.baseline, r.meko) || 1;
          return (
            <div key={i} style={{ marginBottom: 34 }}>
              <div style={{ fontSize: 28, marginBottom: 8 }}>{r.label} <span style={{ color: r.bad ? RED : GREEN, fontWeight: 800, marginLeft: 12 }}>{r.delta}</span></div>
              {[["baseline (no memory)", r.baseline, RED], ["FixForward + Meko", r.meko, GREEN]].map(([name, v, c]) => (
                <div key={String(name)} style={{ display: "flex", alignItems: "center", gap: 14, marginBottom: 6 }}>
                  <div style={{ width: 290, fontSize: 22, color: MUTED }}>{name}</div>
                  <div style={{ height: 30, width: `${(Number(v) / max) * 1100 * grow}px`, background: String(c), borderRadius: 6 }} />
                  <div style={{ fontSize: 22 }}>{(r.format || "{}").replace("{}", Number(v).toLocaleString("en-US", { maximumFractionDigits: 2 }))}</div>
                </div>
              ))}
            </div>
          );
        })}
      </div>
      <Caption lines={scene.captions} seconds={scene.seconds} />
    </AbsoluteFill>
  );
};

const Outro: React.FC<{ scene: Scene }> = ({ scene }) => (
  <AbsoluteFill style={{ ...font, background: BG, justifyContent: "center", alignItems: "center", textAlign: "center" }}>
    <FadeIn><div style={{ fontSize: 86, fontWeight: 800 }}>{scene.title}</div></FadeIn>
    <FadeIn delay={10}><div style={{ fontSize: 34, color: MUTED, marginTop: 20 }}>{scene.subtitle}</div></FadeIn>
    <FadeIn delay={20}><div style={{ fontSize: 34, color: GREEN, marginTop: 40 }}>{scene.kicker}</div></FadeIn>
  </AbsoluteFill>
);

const SceneView: React.FC<{ scene: Scene }> = ({ scene }) => {
  switch (scene.kind) {
    case "title": return <Title scene={scene} />;
    case "architecture": return <Architecture scene={scene} />;
    case "screens": return <Screens scene={scene} />;
    case "bars": return <Bars scene={scene} />;
    default: return <Outro scene={scene} />;
  }
};

export const FixForward: React.FC = () => {
  let start = 0;
  return (
    <AbsoluteFill style={{ background: BG }}>
      {timeline.map((scene) => {
        const from = start;
        const frames = Math.round(scene.seconds * FPS);
        start += frames;
        return (
          <Sequence key={scene.id} from={from} durationInFrames={frames}>
            <SceneView scene={scene} />
            {scene.audio ? <Audio src={staticFile(scene.audio)} /> : null}
          </Sequence>
        );
      })}
    </AbsoluteFill>
  );
};

export const Root: React.FC = () => {
  const total = timeline.reduce((acc, s) => acc + Math.round(s.seconds * FPS), 0);
  return (
    <>
      <Composition id="FixForward" component={FixForward} durationInFrames={total} fps={FPS} width={1920} height={1080} />
      <Composition id="Deck" component={Deck} durationInFrames={DECK_SLIDES} fps={1} width={1920} height={1080} />
    </>
  );
};
