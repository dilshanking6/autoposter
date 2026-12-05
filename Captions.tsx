import React from "react";
import {spring, useCurrentFrame, useVideoConfig} from "remotion";
import {Line, Scene, Theme} from "../types";

const STY = [{size: 68, rot: -1.4}, {size: 78, rot: 1.2}, {size: 62, rot: 0.4}, {size: 74, rot: -0.8}];

// Roman Hinglish captions: group size/tilt/position badalta rehta hai; numbers aur Names bade+colored; bolne wala shabd pop
export const Captions: React.FC<{scenes: Scene[]; theme: Theme; style: string}> = ({scenes, theme}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  let line: Line | null = null;
  let si = 0;
  for (let i = 0; i < scenes.length; i++) {
    for (const l of scenes[i].lines) {
      if (t >= l.start - 0.03) {
        line = l;
        si = i;
      }
    }
  }
  if (!line || t > line.end + 0.6) return null;
  const L: Line = line;
  let wi = 0;
  L.words.forEach((w, i) => {
    if (t >= w.start) wi = i;
  });
  const chunk = Math.floor(wi / 3);
  const group = L.words.slice(chunk * 3, chunk * 3 + 3);
  const st = STY[(si * 3 + chunk) % STY.length];
  const light = theme.mode === "light";
  return (
    <div style={{position: "absolute", left: 40, right: 40, bottom: 310 + (chunk % 2) * 46, display: "flex", flexWrap: "wrap",
      justifyContent: "center", gap: "6px 20px", transform: `rotate(${st.rot}deg)`}}>
      {group.map((w, k) => {
        const idx = chunk * 3 + k;
        const active = idx === wi;
        const spoken = idx < wi;
        const emph = /\d/.test(w.w) || (idx > 0 && /^[A-Z]/.test(w.w));
        const sp = active ? spring({frame: frame - Math.round(w.start * fps), fps, config: {damping: 12, stiffness: 240, mass: 0.5}}) : 1;
        const base: React.CSSProperties = {
          fontSize: st.size, fontWeight: 800, lineHeight: 1.22, display: "inline-block",
          transform: `scale(${(active ? 0.9 + 0.2 * Math.min(1.1, sp) : 1) * (emph ? 1.12 : 1)})`,
          color: emph ? theme.accent2 : light ? (active ? theme.pillText : theme.ink) : active ? theme.accent : theme.ink,
          opacity: active || spoken ? 1 : 0.5,
          WebkitTextStroke: light ? "0px" : "0px",
          textShadow: light ? "0 2px 0 rgba(255,255,255,0.8)" : active ? `0 0 30px ${theme.accent}, 0 5px 16px #000` : "0 5px 16px #000, 0 0 3px #000",
        };
        if (active && light) Object.assign(base, {background: theme.pill, borderRadius: 16, padding: "0 18px", color: theme.pillText});
        return <span key={idx} style={base}>{w.w}</span>;
      })}
    </div>
  );
};
