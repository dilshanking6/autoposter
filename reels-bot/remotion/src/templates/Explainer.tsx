import React from "react";
import {AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig} from "remotion";
import {ReelProps} from "../types";
import {SceneWrap} from "../components/SceneWrap";
import {getSceneIndex, keyword, outline} from "../utils";

// Style B: clean explainer - step dots + arrows, icon circle, keyword, animated stat bar
export const Explainer: React.FC<ReelProps> = ({scenes, theme, transition}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  const si = getSceneIndex(scenes, t);
  const sc = scenes[si];
  const local = frame - Math.round(sc.start * fps);
  const pop = spring({frame: local, fps, config: {damping: 10, stiffness: 160}});
  const underline = interpolate(local, [6, 24], [0, 100], {extrapolateLeft: "clamp", extrapolateRight: "clamp"});
  const num = sc.stat ? parseFloat(String(sc.stat.value).replace(/[^0-9.]/g, "")) : NaN;
  const fill = sc.stat
    ? (String(sc.stat.value).includes("%") && !isNaN(num) ? Math.min(100, num) : 72) : 0;
  const barW = interpolate(local, [10, 40], [0, fill], {extrapolateLeft: "clamp", extrapolateRight: "clamp"});
  return (
    <AbsoluteFill>
      <div style={{position: "absolute", top: 300, left: 0, right: 0, display: "flex", justifyContent: "center", alignItems: "center", gap: 14}}>
        {scenes.map((_, i) => (
          <React.Fragment key={i}>
            <div style={{width: i === si ? 30 : 20, height: i === si ? 30 : 20, borderRadius: "50%",
              background: i <= si ? theme.accent : "transparent", border: `4px solid ${theme.accent}`}} />
            {i < scenes.length - 1 && <div style={{fontSize: 30, color: i < si ? theme.accent : "#ffffff55"}}>➜</div>}
          </React.Fragment>
        ))}
      </div>
      <SceneWrap start={sc.start} transition={transition}>
        <AbsoluteFill style={{alignItems: "center", justifyContent: "center", paddingBottom: 160}}>
          <div style={{width: 360, height: 360, borderRadius: "50%", display: "flex", alignItems: "center",
            justifyContent: "center", fontSize: 190, transform: `scale(${0.6 + 0.4 * Math.min(1.1, pop)})`,
            background: `linear-gradient(135deg, ${theme.accent}33, ${theme.accent2}33)`,
            border: `6px solid ${theme.accent}`, boxShadow: `0 0 60px ${theme.accent}66`}}>
            {sc.emoji}
          </div>
          <div style={{marginTop: 50, fontSize: 130, color: theme.accent, textShadow: outline(8), textAlign: "center", padding: "0 40px"}}>
            {keyword(sc)}
          </div>
          <div style={{height: 10, width: `${underline * 6}px`, maxWidth: 600, borderRadius: 5, background: theme.accent2, marginTop: 8}} />
          {sc.stat && (
            <div style={{marginTop: 40, width: 760, padding: "26px 36px", borderRadius: 32, background: "#00000066", border: `3px solid ${theme.accent2}`}}>
              <div style={{display: "flex", justifyContent: "space-between", alignItems: "baseline"}}>
                <span style={{fontSize: 110, color: theme.accent2, textShadow: outline(5)}}>{sc.stat.value}</span>
                <span style={{fontSize: 46}}>{sc.stat.label}</span>
              </div>
              <div style={{height: 26, borderRadius: 13, background: "#ffffff22", marginTop: 14}}>
                <div style={{height: 26, borderRadius: 13, width: `${barW}%`, background: `linear-gradient(90deg, ${theme.accent}, ${theme.accent2})`}} />
              </div>
            </div>
          )}
        </AbsoluteFill>
      </SceneWrap>
    </AbsoluteFill>
  );
};
