import React, {useEffect, useState} from "react";
import {AbsoluteFill, Audio, continueRender, delayRender, spring, staticFile, useCurrentFrame, useVideoConfig} from "remotion";
import {ReelProps} from "./types";
import {FONTS} from "./fonts";
import {Background} from "./components/Background";
import {Header} from "./components/Header";
import {Captions} from "./components/Captions";
import {ImageBackdrop} from "./components/ImageBackdrop";
import {Stickers} from "./components/Stickers";
import {Ticker} from "./components/Ticker";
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
  const dark = props.theme.mode === "dark";

  // scene entrance (random style: slide/zoom/fade/scroll) + camera zoom in/out + har line par punch-zoom
  const p = Math.min(1, Math.max(0, spring({frame: Math.round(local * fps), fps, config: {damping: 16, stiffness: 140}})));
  let move = "";
  if (props.transition === "slide") move = `translateX(${(1 - p) * 260}px) `;
  if (props.transition === "zoom") move = `scale(${0.88 + 0.12 * p}) `;
  if (props.transition === "scroll") move = `translateY(${(1 - p) * 520}px) `;
  const prog = Math.min(1, local / Math.max(1, dur));
  const base = si % 2 === 0 ? 1.07 - 0.07 * prog : 1 + 0.07 * prog; // alternate zoom-out / zoom-in
  let lineStart = 0;
  props.scenes.forEach((s) => s.lines.forEach((l) => {
    if (t >= l.start) lineStart = l.start;
  }));
  const punch = 0.045 * Math.exp(-(t - lineStart) * 7) * Math.min(1, (t - lineStart) * 40 + 0.2);
  const cam = base + punch;
  const tickerWords = props.scenes.flatMap((s) => s.chips ?? []).slice(0, 8);

  return (
    <AbsoluteFill style={{fontFamily: font, color: props.theme.ink, textShadow: dark ? "0 3px 14px rgba(0,0,0,0.75)" : "none"}}>
      <Background style={props.style} theme={props.theme} seed={props.seed} />
      {sc.image ? <ImageBackdrop key={"i" + si} src={sc.image} t={local} dur={dur} theme={props.theme} seed={props.seed + si} /> : null}
      <AbsoluteFill style={{opacity: Math.min(1, p * 1.5), transform: `${move}scale(${cam})`}}>
        <Comp key={si} scene={sc} theme={props.theme} t={local} dur={dur} series={props.series} />
      </AbsoluteFill>
      <Stickers key={"s" + si} items={sc.stickers ?? []} chips={sc.chips ?? []} t={local} dur={dur} theme={props.theme} />
      <Ticker words={tickerWords} t={t} theme={props.theme} />
      <Header props={props} scene={sc} />
      <Captions scenes={props.scenes} theme={props.theme} style={props.style} />
      <Audio src={staticFile("audio.wav")} />
    </AbsoluteFill>
  );
};
