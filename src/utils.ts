import {spring} from "remotion";
import {Scene} from "./types";

export const clamp = (x: number, a: number, b: number) => Math.min(b, Math.max(a, x));

export const sceneIndexAt = (scenes: Scene[], t: number) => {
  let idx = 0;
  for (let i = 0; i < scenes.length; i++) if (t >= scenes[i].start - 0.05) idx = i;
  return idx;
};

// scene ke andar spring pop (t = scene start se seconds)
export const pop = (t: number, at: number, fps = 30, damping = 14) =>
  clamp(spring({frame: Math.max(0, Math.round((t - at) * fps)), fps, config: {damping, stiffness: 170, mass: 0.7}}), 0, 1.2);

// i-th item kab dikhe (scene ke pehle ~65% me barabar spacing)
export const revealAt = (i: number, n: number, dur: number) => 0.3 + (i / Math.max(1, n)) * dur * 0.65;

export const parseStat = (v: string) => {
  const m = String(v).match(/^([^\d\-]*)(-?[\d,]*\.?\d+)(.*)$/);
  if (!m) return null;
  const num = parseFloat(m[2].replace(/,/g, ""));
  return {pre: m[1], num, post: m[3], decimals: (m[2].split(".")[1] || "").length, comma: m[2].includes(",")};
};

export const fmtNum = (n: number, decimals: number, comma: boolean) => {
  const s = n.toFixed(decimals);
  return comma ? Number(s).toLocaleString("en-US", {minimumFractionDigits: decimals, maximumFractionDigits: decimals}) : s;
};

export const bigSize = (text: string, max = 120) => (text.length <= 22 ? max : text.length <= 38 ? max * 0.84 : max * 0.7);
