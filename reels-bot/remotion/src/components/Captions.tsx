import React from "react";
import {spring, useCurrentFrame, useVideoConfig} from "remotion";
import {Scene, Theme} from "../types";
import {clean, getSceneIndex, outline} from "../utils";

// Viral word-by-word captions: 3 shabd ka group, bolne wala shabd highlight + pop
export const Captions: React.FC<{scenes: Scene[]; theme: Theme}> = ({scenes, theme}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  if (t < scenes[0].start - 0.05) return null;
  const sc = scenes[getSceneIndex(scenes, t)];
  let wi = 0;
  sc.words.forEach((w, i) => {
    if (t >= w.start) wi = i;
  });
  const chunk = Math.floor(wi / 3);
  const group = sc.words.slice(chunk * 3, chunk * 3 + 3);
  return (
    <div style={{position: "absolute", left: 50, right: 50, bottom: 430, display: "flex",
      flexWrap: "wrap", justifyContent: "center", gap: "10px 24px"}}>
      {group.map((w, k) => {
        const idx = chunk * 3 + k;
        const active = idx === wi;
        const pop = active ? spring({frame: frame - Math.round(w.start * fps), fps, config: {damping: 12, stiffness: 220, mass: 0.5}}) : 1;
        const emph = sc.emphasis.some((e) => clean(e) === clean(w.w));
        return (
          <span key={idx} style={{fontSize: 86, lineHeight: 1.15, display: "inline-block",
            color: active ? theme.accent : emph ? theme.accent2 : theme.text,
            transform: `scale(${active ? 0.85 + 0.25 * pop : 1})`, textShadow: outline(8)}}>
            {w.w}
          </span>
        );
      })}
    </div>
  );
};
