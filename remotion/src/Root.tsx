import React from "react";
import {Composition} from "remotion";
import {Reel} from "./Reel";
import {ReelProps} from "./types";

const defaultProps: ReelProps = {
  channelName: "@GyaanReels",
  template: "kinetic",
  theme: {bg1: "#0a0a1f", bg2: "#2b0a4d", accent: "#00f0ff", accent2: "#ff2bd6", text: "#ffffff"},
  fontKey: "hind",
  durationSec: 6,
  seed: 1,
  transition: "slide",
  scenes: [
    {text: "क्या आप जानते हैं", start: 0.3, end: 2, emoji: "🧠", emphasis: ["जानते"], stat: null,
      words: [{w: "क्या", start: 0.3, end: 0.7}, {w: "आप", start: 0.7, end: 1.0}, {w: "जानते", start: 1.0, end: 1.5}, {w: "हैं", start: 1.5, end: 2}]},
  ],
};

export const Root: React.FC = () => (
  <Composition
    id="Reel"
    component={Reel}
    durationInFrames={180}
    fps={30}
    width={1080}
    height={1920}
    defaultProps={defaultProps}
    calculateMetadata={({props}) => ({
      durationInFrames: Math.max(30, Math.ceil(props.durationSec * 30)),
    })}
  />
);
