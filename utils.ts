import {Scene, Word} from "./types";

export const clean = (w: string) => w.replace(/[।,.!?"'“”‘’:;—\-…()]/g, "").trim();

export const getSceneIndex = (scenes: Scene[], t: number) => {
  let idx = 0;
  for (let i = 0; i < scenes.length; i++) {
    if (t >= scenes[i].start - 0.05) idx = i;
  }
  return idx;
};

export const activeWord = (scenes: Scene[], t: number): (Word & {sceneIndex: number}) | null => {
  let found: (Word & {sceneIndex: number}) | null = null;
  scenes.forEach((s, si) => {
    s.words.forEach((w) => {
      if (t >= w.start) found = {...w, sceneIndex: si};
    });
  });
  return found;
};

export const keyword = (s: Scene) => {
  if (s.emphasis && s.emphasis.length) return clean(s.emphasis[0]);
  const words = s.text.split(" ").map(clean).filter(Boolean);
  return words.sort((a, b) => b.length - a.length)[0] ?? "";
};

export const outline = (px = 8) =>
  `-${px}px -${px}px 0 #000, ${px}px -${px}px 0 #000, -${px}px ${px}px 0 #000, ${px}px ${px}px 0 #000, 0 ${px + 4}px ${px * 2}px rgba(0,0,0,0.6)`;
