import React, {useEffect, useState} from "react";
import {AbsoluteFill, Audio, continueRender, delayRender, spring, staticFile, useCurrentFrame, useVideoConfig} from "remotion";
import {ReelProps} from "./types";
import {FONTS} from "./fonts";
import {Background} from "./components/Background";
import {Header} from "./components/Header";
import {Captions} from "./components/Captions";
import {SCENES} from "./components/Scenes";
import {sceneIndexAt} from "./utils";

const useKatexReady = (needed: boolean) => {
  const [handle] = useState(() => (needed ? delayRender("katex fonts", {timeoutInMilliseconds: 60000}) : null));
  useEffect(() => {
    if (handle === null) return;
    const loads = ["16px KaTeX_Main", "italic 16px KaTeX_Math", "bold 16px KaTeX_Main", "16px KaTeX_Size1", "16px KaTeX_Size2", "16px KaTeX_AMS"]
      .map((f) => document.fonts.load(f).catch(() => null));
    Promise.all(loads).then(() => continueRender(handle), () => continueRender(handle));
  }, [handle]);
};

export const Reel: React.FC<ReelProps> = (props) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  useKatexReady(props.scenes.some((s) => s.type === "formula"));
  const font = FONTS[props.fontKey] ?? FONTS.poppins;
  const si = sceneIndexAt(props.scenes, t);
  const sc = props.scenes[si];
  const next = props.scenes[si + 1];
  const sceneStart = si === 0 ? 0 : sc.start;
  const dur = (next ? next.start : props.durationSec) - sceneStart;
  const local = Math.max(0, t - sceneStart);
  const Comp = SCENES[sc.type] ?? SCENES.title;

  // scene entrance (transition style random per video)
  const p = Math.min(1, Math.max(0, spring({frame: Math.round(local * fps), fps, config: {damping: 16, stiffness: 140}})));
  let transform = "none";
  if (props.transition === "slide") transform = `translateX(${(1 - p) * 260}px)`;
  if (props.transition === "zoom") transform = `scale(${0.88 + 0.12 * p})`;

  return (
    <AbsoluteFill style={{fontFamily: font, color: props.theme.ink}}>
      <Background style={props.style} theme={props.theme} seed={props.seed} />
      <AbsoluteFill style={{opacity: Math.min(1, p * 1.5), transform}}>
        <Comp key={si} scene={sc} theme={props.theme} t={local} dur={dur} series={props.series} />
      </AbsoluteFill>
      <Header props={props} scene={sc} />
      <Captions scenes={props.scenes} theme={props.theme} style={props.style} />
      <Audio src={staticFile("audio.wav")} />
    </AbsoluteFill>
  );
};
