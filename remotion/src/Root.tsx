import React from "react";
import {Composition} from "remotion";
import {Reel} from "./Reel";
import {ReelProps} from "./types";

const w = (s: string, a: number, b: number) => {
  const ws = s.split(" ");
  const d = (b - a) / ws.length;
  return ws.map((x, i) => ({w: x, start: a + i * d, end: a + (i + 1) * d}));
};

const defaultProps: ReelProps = {
  channelName: "@GyaanReels",
  series: {name: "Exam Formula Lab", part: 1},
  style: "paper",
  theme: {mode: "light", bg: "#f7ecd3", bg2: "#efdfb8", ink: "#1b1f2e", muted: "#6b6350", accent: "#e03b3b", accent2: "#2563eb",
    accent3: "#15803d", accent4: "#7c3aed", card: "#ffffff", border: "#1b1f2e", pill: "#e03b3b", pillText: "#ffffff"},
  fontKey: "poppins",
  durationSec: 8,
  chapters: ["Formula"],
  seed: 3,
  transition: "slide",
  scenes: [
    {type: "hook", chapter: "Formula", title: "Mirror formula", start: 0.3, end: 3,
      lines: [{caption: "Mirror formula yaad nahi rehta", start: 0.3, end: 3, words: w("Mirror formula yaad nahi rehta", 0.3, 3)}],
      data: {big: "Mirror formula yaad nahi rehta?", sub: ""}},
    {type: "formula", chapter: "Formula", title: "Formula", start: 3.2, end: 8,
      lines: [{caption: "Ye lo asaan trick", start: 3.2, end: 8, words: w("Ye lo asaan trick", 3.2, 8)}],
      data: {formulas: [{label: "MIRROR = MORE", latex: "\\frac{1}{v}+\\frac{1}{u}=\\frac{1}{f}", note: "plus wala", tone: "blue"}]}},
  ],
};

export const Root: React.FC = () => (
  <Composition
    id="Reel"
    component={Reel}
    durationInFrames={240}
    fps={30}
    width={1080}
    height={1920}
    defaultProps={defaultProps}
    calculateMetadata={({props}) => ({durationInFrames: Math.max(30, Math.ceil(props.durationSec * 30))})}
  />
);
