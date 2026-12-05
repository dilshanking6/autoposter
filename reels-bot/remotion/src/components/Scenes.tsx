import React from "react";
import {AbsoluteFill, interpolate} from "remotion";
import katex from "katex";
import "katex/dist/katex.min.css";
import {Scene, ReelProps, Theme} from "../types";
import {bigSize, clamp, fmtNum, parseStat, pop, revealAt} from "../utils";
import {MONO} from "../fonts";

type P = {scene: Scene; theme: Theme; t: number; dur: number; series: ReelProps["series"]};

const F = (n: number) => Math.round(n * 1.22);

const Area: React.FC<{children: React.ReactNode; gap?: number}> = ({children, gap = 28}) => (
  <AbsoluteFill style={{padding: "440px 46px 480px 46px", display: "flex", flexDirection: "column",
    justifyContent: "center", alignItems: "stretch", gap}}>{children}</AbsoluteFill>
);

const Card: React.FC<{theme: Theme; color?: string; p?: number; style?: React.CSSProperties; children: React.ReactNode}> =
  ({theme, color, p = 1, style, children}) => (
    <div style={{background: theme.mode === "light" ? "rgba(255,255,255,0.93)" : "rgba(8,10,14,0.80)", border: `5px solid ${color ?? theme.border}`, borderRadius: 40, padding: 42,
      boxShadow: theme.mode === "light" ? "0 10px 0 rgba(0,0,0,0.12)" : `0 0 40px ${(color ?? theme.accent)}33`,
      opacity: clamp(p * 1.5, 0, 1), transform: `translateY(${(1 - Math.min(1, p)) * 50}px) scale(${0.94 + 0.06 * Math.min(1, p)})`, ...style}}>
      {children}
    </div>
  );

const Tag: React.FC<{color: string; children: React.ReactNode}> = ({color, children}) => (
  <div style={{display: "inline-block", background: color, color: "#fff", fontSize: F(26), fontWeight: 800, letterSpacing: 2,
    borderRadius: 12, padding: "4px 18px", marginBottom: 14}}>{children}</div>
);

const toneColor = (th: Theme, tone?: string) =>
  tone === "red" ? th.accent : tone === "green" ? th.accent3 : tone === "purple" ? th.accent4 : th.accent2;

export const Hook: React.FC<P> = ({scene, theme, t, series}) => {
  const big = scene.data.big || scene.title;
  const p = pop(t, 0.1);
  return (
    <Area gap={36}>
      <div style={{alignSelf: "center", background: theme.accent, color: "#fff", fontSize: F(28), fontWeight: 800, letterSpacing: 2,
        borderRadius: 40, padding: "8px 28px", opacity: clamp(p * 2, 0, 1)}}>
        SERIES • {series.name.toUpperCase()} • PART {series.part}
      </div>
      <div style={{fontSize: bigSize(big, 138), fontWeight: 800, lineHeight: 1.12, textAlign: "center", color: theme.ink,
        transform: `scale(${0.8 + 0.2 * Math.min(1, p)})`, opacity: clamp(p * 2, 0, 1)}}>{big}</div>
      {scene.data.sub ? <div style={{fontSize: F(44), fontWeight: 600, textAlign: "center", color: theme.muted}}>{scene.data.sub}</div> : null}
    </Area>
  );
};

export const Title: React.FC<P> = ({scene, theme, t}) => {
  const p = pop(t, 0.1);
  const w = interpolate(t, [0.2, 1.0], [0, 360], {extrapolateLeft: "clamp", extrapolateRight: "clamp"});
  return (
    <Area gap={30}>
      <div style={{fontSize: bigSize(scene.data.big || scene.title, 130), fontWeight: 800, lineHeight: 1.12, textAlign: "center",
        color: theme.ink, transform: `scale(${0.85 + 0.15 * Math.min(1, p)})`, opacity: clamp(p * 2, 0, 1)}}>
        {scene.data.big || scene.title}
      </div>
      <div style={{height: 10, width: w, borderRadius: 5, background: theme.accent, alignSelf: "center"}} />
      {scene.data.sub ? <div style={{fontSize: F(44), fontWeight: 600, textAlign: "center", color: theme.muted}}>{scene.data.sub}</div> : null}
    </Area>
  );
};

export const Bullets: React.FC<P> = ({scene, theme, t, dur}) => {
  const items = scene.data.items as {icon: string; head: string; sub?: string}[];
  return (
    <Area>
      <div style={{fontSize: F(52), fontWeight: 800, color: theme.ink, textAlign: "center"}}>{scene.title}</div>
      {items.map((it, i) => {
        const p = pop(t, revealAt(i, items.length, dur));
        const c = [theme.accent, theme.accent2, theme.accent3, theme.accent4][i % 4];
        return (
          <Card key={i} theme={theme} color={c} p={p} style={{display: "flex", alignItems: "center", gap: 28}}>
            <div style={{width: 110, height: 110, borderRadius: 28, background: c + "28", border: `3px solid ${c}`,
              display: "flex", alignItems: "center", justifyContent: "center", fontSize: F(64), flexShrink: 0}}>{it.icon}</div>
            <div>
              <div style={{fontSize: F(44), fontWeight: 800, color: theme.ink, lineHeight: 1.15}}>{it.head}</div>
              {it.sub ? <div style={{fontSize: F(32), fontWeight: 600, color: theme.muted, marginTop: 6}}>{it.sub}</div> : null}
            </div>
          </Card>
        );
      })}
    </Area>
  );
};

export const Formula: React.FC<P> = ({scene, theme, t, dur}) => {
  const fs = scene.data.formulas as {label: string; latex: string; note?: string; tone?: string}[];
  return (
    <Area>
      {fs.map((f, i) => {
        const p = pop(t, revealAt(i, fs.length, dur));
        const c = toneColor(theme, f.tone);
        let html = "";
        try {
          html = katex.renderToString(f.latex, {throwOnError: false, displayMode: true});
        } catch (e) {
          html = f.latex;
        }
        return (
          <Card key={i} theme={theme} color={c} p={p}>
            <div style={{display: "flex", alignItems: "center", gap: 20}}>
              <div style={{width: 72, height: 72, borderRadius: 16, background: c, color: "#fff", fontSize: F(44), fontWeight: 800,
                display: "flex", alignItems: "center", justifyContent: "center"}}>{(f.label || "?").charAt(0).toUpperCase()}</div>
              <div style={{fontSize: F(42), fontWeight: 800, color: theme.ink}}>{f.label}</div>
            </div>
            <div style={{fontSize: F(64), color: theme.ink, textAlign: "center", margin: "10px 0"}} dangerouslySetInnerHTML={{__html: html}} />
            {f.note ? <div style={{fontSize: F(34), fontWeight: 700, color: c, textAlign: "center"}}>{f.note}</div> : null}
          </Card>
        );
      })}
    </Area>
  );
};

export const Compare: React.FC<P> = ({scene, theme, t, dur}) => {
  const sides = [scene.data.left, scene.data.right] as {head: string; points: string[]}[];
  const cols = [theme.accent2, theme.accent];
  return (
    <Area gap={20}>
      {sides.map((s, i) => {
        const p = pop(t, revealAt(i, 2, dur));
        return (
          <React.Fragment key={i}>
            <Card theme={theme} color={cols[i]} p={p}>
              <Tag color={cols[i]}>{s.head.toUpperCase()}</Tag>
              {s.points.map((pt, k) => (
                <div key={k} style={{fontSize: F(42), fontWeight: 700, color: theme.ink, margin: "8px 0", lineHeight: 1.25}}>
                  <span style={{color: cols[i]}}>● </span>{pt}
                </div>
              ))}
            </Card>
            {i === 0 && <div style={{alignSelf: "center", fontSize: F(40), fontWeight: 800, color: theme.muted, opacity: clamp(p, 0, 1)}}>VS</div>}
          </React.Fragment>
        );
      })}
    </Area>
  );
};

export const Steps: React.FC<P> = ({scene, theme, t, dur}) => {
  const items = scene.data.items as string[];
  return (
    <Area gap={10}>
      <div style={{fontSize: F(50), fontWeight: 800, color: theme.ink, textAlign: "center", marginBottom: 10}}>{scene.title}</div>
      {items.map((it, i) => {
        const p = pop(t, revealAt(i, items.length, dur));
        const c = [theme.accent2, theme.accent3, theme.accent4, theme.accent, theme.accent2][i % 5];
        return (
          <React.Fragment key={i}>
            <Card theme={theme} color={c} p={p} style={{display: "flex", alignItems: "center", gap: 24, padding: 26}}>
              <div style={{width: 74, height: 74, borderRadius: "50%", background: c, color: "#fff", fontSize: F(40), fontWeight: 800,
                display: "flex", alignItems: "center", justifyContent: "center", flexShrink: 0}}>{i + 1}</div>
              <div style={{fontSize: F(40), fontWeight: 700, color: theme.ink, lineHeight: 1.2}}>{it}</div>
            </Card>
            {i < items.length - 1 && (
              <div style={{alignSelf: "center", fontSize: F(40), color: c, opacity: clamp(p, 0, 1), lineHeight: 1}}>▼</div>
            )}
          </React.Fragment>
        );
      })}
    </Area>
  );
};

export const Stat: React.FC<P> = ({scene, theme, t, dur}) => {
  const st = parseStat(scene.data.value);
  const k = clamp(t / Math.max(1, dur * 0.5), 0, 1);
  const e = 1 - Math.pow(1 - k, 3);
  const shown = st ? `${st.pre}${fmtNum(st.num * e, st.decimals, st.comma)}${st.post}` : String(scene.data.value);
  const p = pop(t, 0.1);
  return (
    <Area gap={20}>
      <div style={{alignSelf: "center", background: theme.accent + "30", border: `3px solid ${theme.accent}`, color: theme.ink,
        fontSize: F(34), fontWeight: 700, borderRadius: 40, padding: "6px 26px"}}>{scene.title}</div>
      <div style={{fontSize: F(230), fontWeight: 800, textAlign: "center", color: theme.accent, lineHeight: 1.05,
        transform: `scale(${0.85 + 0.15 * Math.min(1, p)})`, textShadow: theme.mode === "dark" ? `0 0 60px ${theme.accent}88` : "none"}}>{shown}</div>
      <div style={{fontSize: F(54), fontWeight: 800, textAlign: "center", color: theme.ink}}>{scene.data.label}</div>
      {scene.data.sub ? <div style={{fontSize: F(36), fontWeight: 600, textAlign: "center", color: theme.muted}}>{scene.data.sub}</div> : null}
    </Area>
  );
};

export const Bars: React.FC<P> = ({scene, theme, t, dur}) => {
  const items = scene.data.items as {label: string; value: number}[];
  const max = Math.max(...items.map((i) => i.value), 1);
  const unit = scene.data.unit || "";
  return (
    <Area gap={22}>
      <div style={{fontSize: F(50), fontWeight: 800, color: theme.ink, textAlign: "center"}}>{scene.title}</div>
      <Card theme={theme} color={theme.accent2} p={pop(t, 0.1)} style={{padding: 40}}>
        {items.map((it, i) => {
          const k = clamp((t - revealAt(i, items.length, dur)) / 0.9, 0, 1);
          const c = [theme.accent2, theme.accent3, theme.accent4, theme.accent][i % 4];
          return (
            <div key={i} style={{margin: "18px 0"}}>
              <div style={{display: "flex", justifyContent: "space-between", fontSize: F(36), fontWeight: 700, color: theme.ink}}>
                <span>{it.label}</span><span style={{color: c}}>{fmtNum(it.value * k, Number.isInteger(it.value) ? 0 : 1, false)}{unit}</span>
              </div>
              <div style={{height: 38, borderRadius: 19, background: theme.border + "22", marginTop: 8}}>
                <div style={{height: 38, borderRadius: 19, width: `${(it.value / max) * 100 * k}%`, background: c}} />
              </div>
            </div>
          );
        })}
      </Card>
    </Area>
  );
};

export const Callout: React.FC<P> = ({scene, theme, t}) => {
  const kind = scene.data.kind || "tip";
  const c = kind === "trap" ? theme.accent : kind === "remember" ? theme.accent4 : theme.accent3;
  const tag = kind === "trap" ? "TRAP!" : kind === "remember" ? "YAAD RAKHO" : "PRO TIP";
  const p = pop(t, 0.15);
  const shake = kind === "trap" ? Math.sin(t * 40) * 6 * (1 - Math.min(1, p)) : 0;
  return (
    <Area>
      <Card theme={theme} color={c} p={p} style={{padding: 50, transform: `translateX(${shake}px) scale(${0.92 + 0.08 * Math.min(1, p)})`}}>
        <Tag color={c}>{tag}</Tag>
        <div style={{fontSize: F(56), fontWeight: 800, color: theme.ink, lineHeight: 1.22}}>{scene.data.text}</div>
      </Card>
    </Area>
  );
};

export const Code: React.FC<P> = ({scene, theme, t, dur}) => {
  const lines = scene.data.lines as string[];
  const total = lines.reduce((a, l) => a + l.length + 1, 0);
  const typed = Math.floor(clamp((t - 0.3) / Math.max(1, dur * 0.7), 0, 1) * total);
  let used = 0;
  return (
    <Area>
      <div style={{fontSize: F(46), fontWeight: 800, color: theme.ink, textAlign: "center"}}>{scene.title}</div>
      <div style={{background: "#0d1117", borderRadius: 30, border: `3px solid ${theme.accent}`, overflow: "hidden",
        boxShadow: `0 0 50px ${theme.accent}44`}}>
        <div style={{display: "flex", gap: 12, padding: "18px 24px", background: "#161b22"}}>
          {["#ff5f56", "#ffbd2e", "#27c93f"].map((c) => <div key={c} style={{width: 20, height: 20, borderRadius: "50%", background: c}} />)}
          <div style={{marginLeft: 16, color: "#8b949e", fontSize: F(24), fontFamily: MONO}}>{scene.data.lang || "terminal"}</div>
        </div>
        <div style={{padding: "28px 32px", fontFamily: MONO, fontSize: F(34), lineHeight: 1.55, minHeight: 520}}>
          {lines.map((l, i) => {
            const n = clamp(typed - used, 0, l.length);
            used += l.length + 1;
            const shown = l.slice(0, n);
            const col = l.startsWith("$") ? "#3fb950" : l.startsWith("#") || l.startsWith("//") ? "#8b949e" : "#e6edf3";
            const cursor = n > 0 && n < l.length;
            return <div key={i} style={{color: col, whiteSpace: "pre-wrap", wordBreak: "break-all", minHeight: 52}}>{shown}{cursor ? "▌" : ""}</div>;
          })}
        </div>
      </div>
    </Area>
  );
};

export const Repo: React.FC<P> = ({scene, theme, t, dur}) => {
  const d = scene.data;
  const k = clamp(t / Math.max(1, dur * 0.5), 0, 1);
  const stars = Math.round((d.stars || 0) * (1 - Math.pow(1 - k, 3)));
  const p = pop(t, 0.1);
  return (
    <Area>
      <Card theme={theme} color={theme.accent} p={p} style={{padding: 44}}>
        <div style={{fontSize: F(34), fontWeight: 600, color: theme.muted}}>{d.owner} /</div>
        <div style={{fontSize: F(78), fontWeight: 800, color: theme.accent, lineHeight: 1.1, wordBreak: "break-word"}}>{d.name}</div>
        <div style={{fontSize: F(38), fontWeight: 600, color: theme.ink, margin: "20px 0", lineHeight: 1.3}}>{d.desc}</div>
        <div style={{display: "flex", gap: 36, fontSize: F(40), fontWeight: 800, color: theme.ink, flexWrap: "wrap"}}>
          <span>⭐ {stars.toLocaleString("en-US")}</span>
          <span>🍴 {(d.forks || 0).toLocaleString("en-US")}</span>
          {d.lang ? <span style={{color: theme.accent2}}>● {d.lang}</span> : null}
        </div>
        <div style={{display: "flex", gap: 12, flexWrap: "wrap", marginTop: 22}}>
          {(d.topics || []).slice(0, 5).map((tp: string) => (
            <span key={tp} style={{fontSize: F(28), fontWeight: 700, background: theme.accent2 + "28", color: theme.accent2,
              borderRadius: 30, padding: "4px 20px"}}>{tp}</span>
          ))}
        </div>
      </Card>
    </Area>
  );
};

export const Phone: React.FC<P> = ({scene, theme, t, dur}) => {
  const d = scene.data;
  const metrics = (d.metrics || []) as {label: string; value: string; pct: number}[];
  const rows = (d.rows || []) as {title: string; sub?: string; tag?: string}[];
  const p = pop(t, 0.1);
  const rot = interpolate(t, [0, dur], [-16, 10], {extrapolateLeft: "clamp", extrapolateRight: "clamp"});
  const rx = 6 * Math.sin(t * 0.8);
  const cols = [theme.accent, theme.accent2, theme.accent4, theme.accent3];
  return (
    <AbsoluteFill style={{padding: "400px 0 470px 0", alignItems: "center", justifyContent: "center", perspective: 1600}}>
      <div style={{width: 600, height: 1010, borderRadius: 78, background: "#07090c", border: `5px solid ${theme.accent}66`, padding: 16,
        boxShadow: `0 0 80px ${theme.accent}44`, opacity: clamp(p * 2, 0, 1),
        transform: `rotateY(${rot}deg) rotateX(${rx}deg) scale(${0.9 + 0.1 * Math.min(1, p)})`}}>
        <div style={{width: "100%", height: "100%", borderRadius: 62, background: "linear-gradient(180deg,#0c1218,#0a0f14)", padding: "44px 30px", overflow: "hidden"}}>
          <div style={{width: 130, height: 28, borderRadius: 14, background: "#000", margin: "-26px auto 18px"}} />
          <div style={{fontSize: F(26), color: "#8b98a5", fontWeight: 600}}>10:24</div>
          <div style={{fontSize: F(44), fontWeight: 800, color: "#fff", margin: "6px 0 20px"}}>{d.screen_title || scene.title}</div>
          <div style={{display: "flex", flexWrap: "wrap", gap: 16, justifyContent: "space-between"}}>
            {metrics.slice(0, 4).map((m, i) => {
              const k = clamp((t - revealAt(i, 4, dur) * 0.6) / 0.8, 0, 1);
              const r = 58, C = 2 * Math.PI * r;
              return (
                <div key={i} style={{width: "47%", background: "#ffffff0d", borderRadius: 26, padding: 14, textAlign: "center"}}>
                  <svg width={140} height={140} viewBox="0 0 140 140">
                    <circle cx="70" cy="70" r={r} stroke="#ffffff1a" strokeWidth="12" fill="none" />
                    <circle cx="70" cy="70" r={r} stroke={cols[i % 4]} strokeWidth="12" fill="none" strokeLinecap="round"
                      strokeDasharray={C} strokeDashoffset={C * (1 - clamp(m.pct / 100, 0, 1) * k)} transform="rotate(-90 70 70)" />
                    <text x="70" y="80" textAnchor="middle" fill="#fff" fontSize="28" fontWeight="800">{m.value}</text>
                  </svg>
                  <div style={{fontSize: F(24), color: "#9aa7b4", fontWeight: 600}}>{m.label}</div>
                </div>
              );
            })}
          </div>
          <div style={{marginTop: 22}}>
            {rows.slice(0, 4).map((r, i) => {
              const rp = pop(t, revealAt(i, 4, dur) + 0.6);
              return (
                <div key={i} style={{display: "flex", justifyContent: "space-between", alignItems: "center", background: "#ffffff0d",
                  borderRadius: 22, padding: "16px 20px", marginBottom: 12, opacity: clamp(rp * 1.6, 0, 1)}}>
                  <div>
                    <div style={{fontSize: F(30), fontWeight: 700, color: "#fff"}}>{r.title}</div>
                    {r.sub ? <div style={{fontSize: F(22), color: "#8b98a5"}}>{r.sub}</div> : null}
                  </div>
                  {r.tag ? <div style={{fontSize: F(24), fontWeight: 800, color: theme.accent, background: theme.accent + "22", borderRadius: 14, padding: "4px 14px"}}>{r.tag}</div> : null}
                </div>
              );
            })}
          </div>
        </div>
      </div>
    </AbsoluteFill>
  );
};

export const Timeline: React.FC<P> = ({scene, theme, t, dur}) => {
  const items = scene.data.items as {year: string; text: string}[];
  const prog = clamp(t / Math.max(1, dur * 0.7), 0, 1);
  return (
    <Area gap={0}>
      <div style={{fontSize: F(50), fontWeight: 800, color: theme.ink, textAlign: "center", marginBottom: 24}}>{scene.title}</div>
      <div style={{position: "relative", paddingLeft: 60}}>
        <div style={{position: "absolute", left: 22, top: 10, width: 8, height: `${prog * 96}%`, background: theme.accent, borderRadius: 4}} />
        {items.map((it, i) => {
          const p = pop(t, revealAt(i, items.length, dur));
          return (
            <div key={i} style={{position: "relative", marginBottom: 34, opacity: clamp(p * 1.6, 0, 1), transform: `translateX(${(1 - Math.min(1, p)) * 60}px)`}}>
              <div style={{position: "absolute", left: -56, top: 10, width: 36, height: 36, borderRadius: "50%", background: theme.accent, border: `5px solid ${theme.bg}`}} />
              <div style={{fontSize: F(46), fontWeight: 800, color: theme.accent}}>{it.year}</div>
              <div style={{fontSize: F(38), fontWeight: 600, color: theme.ink, lineHeight: 1.25}}>{it.text}</div>
            </div>
          );
        })}
      </div>
    </Area>
  );
};

export const Recap: React.FC<P> = ({scene, theme, t, dur}) => {
  const items = scene.data.items as string[];
  return (
    <Area>
      <Card theme={theme} color={theme.accent3} p={pop(t, 0.1)} style={{padding: 44}}>
        <Tag color={theme.accent3}>YAAD RAKHO</Tag>
        {items.map((it, i) => {
          const p = pop(t, revealAt(i, items.length, dur));
          return (
            <div key={i} style={{display: "flex", gap: 20, alignItems: "flex-start", margin: "18px 0", opacity: clamp(p * 1.6, 0, 1)}}>
              <div style={{width: 52, height: 52, borderRadius: 14, background: theme.accent3, color: "#fff", fontSize: F(36), fontWeight: 800,
                display: "flex", alignItems: "center", justifyContent: "center", flexShrink: 0}}>✓</div>
              <div style={{fontSize: F(40), fontWeight: 700, color: theme.ink, lineHeight: 1.25}}>{it}</div>
            </div>
          );
        })}
      </Card>
    </Area>
  );
};

export const Cta: React.FC<P> = ({scene, theme, t}) => {
  const p = pop(t, 0.15);
  const bounce = Math.sin(t * 6) * 14;
  return (
    <Area gap={34}>
      <div style={{fontSize: F(56), fontWeight: 800, color: theme.ink, textAlign: "center", lineHeight: 1.2}}>{scene.data.what}</div>
      <div style={{alignSelf: "center", fontSize: F(40), fontWeight: 700, color: theme.muted}}>Comment me ye word likho</div>
      <div style={{alignSelf: "center", background: theme.accent, color: "#fff", fontSize: F(130), fontWeight: 800, borderRadius: 40,
        padding: "10px 70px", letterSpacing: 6, transform: `scale(${0.8 + 0.2 * Math.min(1, p)})`,
        boxShadow: `0 0 70px ${theme.accent}77`}}>{scene.data.keyword}</div>
      <div style={{alignSelf: "center", fontSize: F(90), transform: `translateY(${bounce}px)`}}>👇</div>
      <div style={{fontSize: F(44), fontWeight: 700, color: theme.ink, textAlign: "center"}}>Link seedha aapke DM me aa jayega 📩</div>
    </Area>
  );
};

export const SCENES: Record<string, React.FC<P>> = {
  hook: Hook, title: Title, bullets: Bullets, formula: Formula, compare: Compare, steps: Steps, stat: Stat,
  bars: Bars, callout: Callout, code: Code, repo: Repo, phone: Phone, timeline: Timeline, recap: Recap, cta: Cta,
};
