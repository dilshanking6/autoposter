export type Word = {w: string; start: number; end: number};
export type Line = {caption: string; start: number; end: number; words: Word[]};
export type SceneType =
  | "hook" | "title" | "bullets" | "formula" | "compare" | "steps" | "stat" | "bars"
  | "callout" | "code" | "repo" | "phone" | "timeline" | "recap" | "cta";
export type Scene = {
  type: SceneType;
  chapter: string;
  title: string;
  start: number;
  end: number;
  lines: Line[];
  data: any;
  image?: string | null;
  stickers?: string[];
  chips?: string[];
};
export type Theme = {
  mode: "light" | "dark";
  bg: string; bg2: string; ink: string; muted: string;
  accent: string; accent2: string; accent3: string; accent4: string;
  card: string; border: string; pill: string; pillText: string;
};
export type ReelProps = {
  channelName: string;
  series: {name: string; part: number};
  style: "paper" | "neon" | "gold";
  theme: Theme;
  fontKey: string;
  durationSec: number;
  scenes: Scene[];
  chapters: string[];
  seed: number;
  transition: "slide" | "zoom" | "fade" | "scroll";
};
