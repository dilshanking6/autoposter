import React from "react";
import {AbsoluteFill, spring, useCurrentFrame, useVideoConfig} from "remotion";

export const SceneWrap: React.FC<{start: number; transition: string; children: React.ReactNode}> = ({start, transition, children}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const local = frame - Math.round(start * fps);
  const p = Math.min(1, Math.max(0, spring({frame: local, fps, config: {damping: 16, stiffness: 140}})));
  let transform = "none";
  if (transition === "slide") transform = `translateX(${(1 - p) * 320}px)`;
  if (transition === "zoom") transform = `scale(${0.8 + 0.2 * p})`;
  return <AbsoluteFill style={{opacity: Math.min(1, p * 1.4), transform}}>{children}</AbsoluteFill>;
};
