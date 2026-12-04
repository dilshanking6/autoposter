import React from "react";
import {spring, useCurrentFrame, useVideoConfig} from "remotion";
import {Scene, Theme} from "../types";

// Roman Hinglish viral captions: 4 shabd ka group, bolne wala shabd highlight (pill ya glow)
export const Captions: React.FC<{scenes: Scene[]; theme: Theme; style: string}> = ({scenes, theme, style}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  let line = null as null | Scene["lines"][number];
  for (const s of scenes) for (const l of s.lines) if (t >= l.start - 0.03) line = l;
  if (!line || t > line.end + 0.6) return null;
  let wi = 0;
  line.words.forEach((w, i) => {
    if (t >= w.start) wi = i;
  });
  const chunk = Math.floor(wi / 4);
  const group = line.words.slice(chunk * 4, chunk * 4 + 4);
  const light = theme.mode === "light";
  return (
    <div style={{position: "absolute", left: 60, right: 60, bottom: 330, display: "flex", flexWrap: "wrap",
      justifyContent: "center", gap: "8px 18px"}}>
      {group.map((w, k) => {
        const idx = chunk * 4 + k;
        const active = idx === wi;
        const spoken = idx < wi;
        const sp = active ? spring({frame: frame - Math.round(w.start * fps), fps, config: {damping: 13, stiffness: 230, mass: 0.5}}) : 1;
        const base: React.CSSProperties = {
          fontSize: 62, fontWeight: 800, lineHeight: 1.25, display: "inline-block",
          transform: `scale(${active ? 0.9 + 0.12 * Math.min(1, sp) : 1})`,
          color: light ? (active ? theme.pillText : theme.ink) : (active ? theme.accent : theme.ink),
          opacity: active || spoken ? 1 : 0.55,
        };
        if (active && light) Object.assign(base, {background: theme.pill, borderRadius: 14, padding: "0 16px"});
        if (!light) base.textShadow = active ? `0 0 28px ${theme.accent}, 0 4px 14px #000` : "0 4px 14px #000";
        return <span key={idx} style={base}>{w.w}</span>;
      })}
    </div>
  );
};
