import React from "react";
import {Theme} from "../types";
import {pop} from "../utils";

const SPOTS = [
  {x: 22, y: 335, s: 178, r: -12},
  {x: 825, y: 350, s: 208, r: 11},
  {x: 28, y: 1190, s: 196, r: 9},
  {x: 815, y: 1215, s: 176, r: -11},
];
const OUTLINE =
  "drop-shadow(6px 0 0 #fff) drop-shadow(-6px 0 0 #fff) drop-shadow(0 6px 0 #fff) drop-shadow(0 -6px 0 #fff) drop-shadow(0 16px 16px rgba(0,0,0,0.45))";

const CHIP_SPOTS = [
  {left: 230, top: 352, r: -3},
  {left: 250, top: 1335, r: 2.5},
  {left: 18, top: 760, r: -7},
];

// Sticker emojis (white outline) + floating chip labels: idhar-udhar chhote bade
export const Stickers: React.FC<{items: string[]; chips: string[]; t: number; dur: number; theme: Theme}> = ({items, chips, t, dur, theme}) => {
  const cols = [theme.accent, theme.accent2, theme.accent4, theme.accent3];
  return (
    <>
      {items.slice(0, 4).map((e, i) => {
        const sp = SPOTS[i];
        const at = Math.min(0.35 + i * 0.85, dur * 0.55);
        const p = pop(t, at, 30, 9);
        const wob = Math.sin(t * 2.2 + i * 1.7) * 6;
        return (
          <div key={i} style={{position: "absolute", left: sp.x, top: sp.y, fontSize: sp.s, lineHeight: 1, opacity: Math.min(1, p * 2),
            transform: `rotate(${sp.r + wob}deg) scale(${p}) translateY(${Math.sin(t * 1.6 + i) * 8}px)`, filter: OUTLINE}}>
            {e}
          </div>
        );
      })}
      {chips.slice(0, 3).map((c, i) => {
        const sp = CHIP_SPOTS[i];
        const at = Math.min(0.9 + i * 1.1, dur * 0.7);
        const p = pop(t, at, 30, 11);
        return (
          <div key={"c" + i} style={{position: "absolute", left: sp.left, top: sp.top, fontSize: 50, fontWeight: 800, color: "#fff",
            background: cols[i % cols.length], border: "5px solid #fff", borderRadius: 26, padding: "6px 26px", whiteSpace: "nowrap",
            boxShadow: "0 10px 22px rgba(0,0,0,0.45)", textShadow: "0 2px 6px rgba(0,0,0,0.5)", opacity: Math.min(1, p * 2),
            transform: `rotate(${sp.r}deg) scale(${p})`}}>
            {c}
          </div>
        );
      })}
    </>
  );
};
