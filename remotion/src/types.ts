export type Word = {w: string; start: number; end: number};
export type Scene = {
  text: string;
  start: number;
  end: number;
  words: Word[];
  emoji: string;
  emphasis: string[];
  stat?: {value: string; label: string} | null;
};
export type Theme = {bg1: string; bg2: string; accent: string; accent2: string; text: string};
export type ReelProps = {
  channelName: string;
  template: "kinetic" | "explainer" | "cinematic";
  theme: Theme;
  fontKey: string;
  durationSec: number;
  scenes: Scene[];
  seed: number;
  transition: "slide" | "zoom" | "fade";
};
