import React from "react";
import {AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig} from "remotion";
import {ReelProps} from "../types";
import {SceneWrap} from "../components/SceneWrap";
import {getSceneIndex, keyword, outline} from "../utils";

// Style E: cinematic - Ken-Burns glowing emoji orb, letter-spaced keyword reveal, scene counter
export const Cinematic: React.FC<ReelProps> = ({scenes, theme, transition}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  const si = getSceneIndex(scenes, t);
  const sc = scenes[si];
  const local = frame - Math.round(sc.start * fps);
  const dur = Math.max(1, Math.round((sc.end - sc.start) * fps));
  const ken = interpolate(local, [0, dur + 20], [1, 1.18], {extrapolateRight: "clamp", extrapolateLeft: "clamp"});
  const reveal = interpolate(local, [4, 26], [0, 100], {extrapolateLeft: "clamp", extrapolateRight: "clamp"});
  const lineW = interpolate(local, [0, 30], [0, 260], {extrapolateLeft: "clamp", extrapolateRight: "clamp"});
  return (
    <SceneWrap start={sc.start} transition={transition}>
      <AbsoluteFill style={{alignItems: "center", justifyContent: "center", paddingBottom: 160}}>
        <div style={{position: "relative", width: 560, height: 560, display: "flex", alignItems: "center",
          justifyContent: "center", transform: `scale(${ken})`}}>
          <div style={{position: "absolute", inset: 0, borderRadius: "50%",
            background: `radial-gradient(circle, ${theme.accent}88 0%, ${theme.accent2}33 45%, transparent 72%)`}} />
          <div style={{fontSize: 280, filter: "drop-shadow(0 20px 40px rgba(0,0,0,0.6))"}}>{sc.emoji}</div>
        </div>
        <div style={{display: "flex", alignItems: "center", gap: 24, marginTop: 40}}>
          <div style={{height: 4, width: lineW, background: theme.accent}} />
          <div style={{fontSize: 34, letterSpacing: 6, color: theme.accent}}>
            {String(si + 1).padStart(2, "0")} / {String(scenes.length).padStart(2, "0")}
          </div>
          <div style={{height: 4, width: lineW, background: theme.accent}} />
        </div>
        <div style={{marginTop: 30, fontSize: 120, letterSpacing: 6, textAlign: "center", padding: "0 40px",
          textShadow: outline(7), clipPath: `inset(0 ${100 - reveal}% 0 0)`}}>
          {keyword(sc)}
        </div>
      </AbsoluteFill>
    </SceneWrap>
  );
};
