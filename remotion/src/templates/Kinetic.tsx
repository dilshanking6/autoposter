import React from "react";
import {AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig} from "remotion";
import {ReelProps} from "../types";
import {activeWord, clean, getSceneIndex, outline} from "../utils";

// Style A: bade glowing words, zoom/shake, scene-change flash (word-by-word = caption bhi yahi hai)
export const Kinetic: React.FC<ReelProps> = ({scenes, theme}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  const scene = scenes[getSceneIndex(scenes, t)];
  const aw = activeWord(scenes, t);
  const word = aw ? clean(aw.w) : "";
  const local = aw ? frame - Math.round(aw.start * fps) : 0;
  const sp = spring({frame: local, fps, config: {damping: 11, stiffness: 220, mass: 0.6}});
  const emph = word.length > 0 && scene.emphasis.some((e) => clean(e) === word);
  const len = Math.max(2, Array.from(word).length);
  const size = Math.min(emph ? 230 : 190, 920 / (len * 0.62));
  const shake = emph ? Math.sin(frame * 2.3) * 10 * (1 - Math.min(1, sp)) : 0;
  const flash = interpolate(frame - Math.round(scene.start * fps), [0, 5], [0.28, 0], {
    extrapolateLeft: "clamp", extrapolateRight: "clamp"});
  const cam = 1 + 0.015 * t + 0.04 * Math.min(1, sp);
  const color = emph ? theme.accent2 : theme.accent;
  return (
    <AbsoluteFill style={{transform: `scale(${cam})`}}>
      <AbsoluteFill style={{alignItems: "center", justifyContent: "center", paddingBottom: 120}}>
        <div style={{fontSize: 170, marginBottom: 50, transform: `translateY(${Math.sin(t * 3) * 12}px)`}}>{scene.emoji}</div>
        <div style={{fontSize: size, lineHeight: 1.2, color, textAlign: "center",
          transform: `translateX(${shake}px) scale(${0.55 + 0.45 * Math.min(1.1, sp)})`,
          textShadow: `${outline(10)}, 0 0 40px ${color}, 0 0 90px ${color}`}}>
          {word}
        </div>
      </AbsoluteFill>
      <AbsoluteFill style={{background: "#fff", opacity: flash}} />
    </AbsoluteFill>
  );
};
