import React from "react";
import {AbsoluteFill, Img, interpolate, staticFile} from "remotion";
import {Theme} from "../types";

// Scene ke topic ki real photo: full-screen, slow Ken-Burns zoom + readable dark/light overlay
export const ImageBackdrop: React.FC<{src: string; t: number; dur: number; theme: Theme; seed: number}> = ({src, t, dur, theme, seed}) => {
  const k = interpolate(t, [0, dur + 1], [1.06, 1.24], {extrapolateLeft: "clamp", extrapolateRight: "clamp"});
  const dir = seed % 2 === 0 ? 1 : -1;
  const pan = interpolate(t, [0, dur + 1], [-30 * dir, 30 * dir], {extrapolateLeft: "clamp", extrapolateRight: "clamp"});
  const fade = interpolate(t, [0, 0.45], [0, 1], {extrapolateLeft: "clamp", extrapolateRight: "clamp"});
  const dark = theme.mode === "dark";
  return (
    <AbsoluteFill style={{opacity: fade}}>
      <Img src={staticFile(src)} style={{width: "100%", height: "100%", objectFit: "cover",
        transform: `translateX(${pan}px) scale(${k})`, filter: dark ? "saturate(1.12) contrast(1.05)" : "saturate(0.95)"}} />
      <AbsoluteFill style={{background: dark
        ? "linear-gradient(180deg, rgba(0,0,0,0.78) 0%, rgba(0,0,0,0.30) 28%, rgba(0,0,0,0.38) 62%, rgba(0,0,0,0.90) 100%)"
        : "linear-gradient(180deg, rgba(247,236,211,0.92) 0%, rgba(247,236,211,0.50) 30%, rgba(247,236,211,0.58) 62%, rgba(247,236,211,0.92) 100%)"}} />
    </AbsoluteFill>
  );
};
