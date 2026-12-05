import React from "react";
import {AbsoluteFill, random, useCurrentFrame, useVideoConfig} from "remotion";
import {Theme} from "../types";

export const Background: React.FC<{style: string; theme: Theme; seed: number}> = ({style, theme, seed}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;

  if (style === "paper") {
    return (
      <AbsoluteFill style={{background: `linear-gradient(180deg, ${theme.bg}, ${theme.bg2})`}}>
        <AbsoluteFill style={{
          backgroundImage: "linear-gradient(rgba(110,90,50,0.16) 2px, transparent 2px), linear-gradient(90deg, rgba(110,90,50,0.16) 2px, transparent 2px)",
          backgroundSize: "54px 54px"}} />
        <AbsoluteFill style={{background: "radial-gradient(ellipse at center, rgba(255,255,255,0) 55%, rgba(120,90,30,0.18) 100%)"}} />
      </AbsoluteFill>
    );
  }

  const dots = Array.from({length: 36}, (_, i) => {
    const x = random(`${seed}-dx${i}`) * 1080;
    const y0 = random(`${seed}-dy${i}`) * 1920;
    const y = (y0 - t * (12 + random(`${seed}-ds${i}`) * 30) + 1920 * 4) % 1920;
    const o = 0.15 + 0.35 * Math.abs(Math.sin(t * 0.8 + i));
    const r = 2 + random(`${seed}-dr${i}`) * 4;
    return <div key={i} style={{position: "absolute", left: x, top: y, width: r, height: r, borderRadius: "50%",
      background: i % 3 === 0 ? theme.accent2 : theme.accent, opacity: o}} />;
  });

  if (style === "neon") {
    return (
      <AbsoluteFill style={{background: `linear-gradient(180deg, ${theme.bg}, ${theme.bg2})`}}>
        <div style={{position: "absolute", left: -200, top: 100, width: 900, height: 900, borderRadius: "50%",
          background: `radial-gradient(circle, ${theme.accent}33 0%, transparent 68%)`}} />
        <div style={{position: "absolute", right: -250, top: 900, width: 1000, height: 1000, borderRadius: "50%",
          background: `radial-gradient(circle, ${theme.accent2}2a 0%, transparent 68%)`}} />
        <div style={{position: "absolute", left: -300, right: -300, bottom: -80, height: 1000,
          backgroundImage: `linear-gradient(${theme.accent}30 2px, transparent 2px), linear-gradient(90deg, ${theme.accent}30 2px, transparent 2px)`,
          backgroundSize: "90px 90px", backgroundPosition: `0px ${(t * 70) % 90}px`,
          transform: "perspective(700px) rotateX(64deg)", transformOrigin: "bottom",
          WebkitMaskImage: "linear-gradient(to top, black 10%, transparent 85%)"}} />
        {dots}
      </AbsoluteFill>
    );
  }

  // gold
  const beam = 20 + 8 * Math.sin(t * 0.4);
  return (
    <AbsoluteFill style={{background: `linear-gradient(160deg, ${theme.bg}, ${theme.bg2})`}}>
      <div style={{position: "absolute", inset: -300, transform: `rotate(${beam}deg)`,
        background: `linear-gradient(90deg, transparent 40%, ${theme.accent}14 50%, transparent 60%)`}} />
      <div style={{position: "absolute", left: 100, top: 300, width: 800, height: 800, borderRadius: "50%",
        background: `radial-gradient(circle, ${theme.accent}22 0%, transparent 65%)`}} />
      <div style={{position: "absolute", right: -200, bottom: 200, width: 900, height: 900, borderRadius: "50%",
        background: `radial-gradient(circle, ${theme.accent2}1c 0%, transparent 65%)`}} />
      {dots}
    </AbsoluteFill>
  );
};
