import React from "react";
import {AbsoluteFill, random, useCurrentFrame, useVideoConfig} from "remotion";
import {Theme} from "../types";

export const Background: React.FC<{template: string; theme: Theme; seed: number}> = ({template, theme, seed}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  const angle = 150 + 25 * Math.sin(t * 0.6);
  const orbs = [0, 1, 2, 3].map((i) => {
    const bx = random(`${seed}-x${i}`) * 1080;
    const by = random(`${seed}-y${i}`) * 1920;
    const size = 500 + random(`${seed}-s${i}`) * 500;
    const x = bx + 90 * Math.sin(t * 0.5 + i * 1.7);
    const y = by + 90 * Math.cos(t * 0.4 + i);
    const c = i % 2 === 0 ? theme.accent : theme.accent2;
    return (
      <div key={i} style={{position: "absolute", left: x - size / 2, top: y - size / 2, width: size, height: size,
        borderRadius: "50%", background: `radial-gradient(circle, ${c}33 0%, ${c}00 70%)`}} />
    );
  });
  return (
    <AbsoluteFill style={{background: `linear-gradient(${angle}deg, ${theme.bg1}, ${theme.bg2})`}}>
      {orbs}
      {template === "kinetic" && (
        <div style={{position: "absolute", inset: -100, opacity: 0.5,
          backgroundImage: `linear-gradient(${theme.accent}22 2px, transparent 2px), linear-gradient(90deg, ${theme.accent}22 2px, transparent 2px)`,
          backgroundSize: "100px 100px", backgroundPosition: `${(frame * 2) % 100}px ${(frame * 3) % 100}px`}} />
      )}
      {template === "cinematic" && (
        <>
          <AbsoluteFill style={{background: "radial-gradient(ellipse at center, rgba(0,0,0,0) 35%, rgba(0,0,0,0.7) 100%)"}} />
          <svg width="1080" height="1920" style={{position: "absolute", inset: 0, opacity: 0.09, mixBlendMode: "overlay"}}>
            <filter id="grain">
              <feTurbulence type="fractalNoise" baseFrequency="0.8" numOctaves={1} seed={frame % 9} />
            </filter>
            <rect width="1080" height="1920" filter="url(#grain)" />
          </svg>
        </>
      )}
    </AbsoluteFill>
  );
};
