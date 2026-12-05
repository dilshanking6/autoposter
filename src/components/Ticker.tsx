import React from "react";
import {Theme} from "../types";

// Scrolling marquee band (reels jaisa "scrolly" feel): chips/keywords loop hote rehte hain
export const Ticker: React.FC<{words: string[]; t: number; theme: Theme}> = ({words, t, theme}) => {
  const unit = (words.length ? words : ["FOLLOW", "SAVE", "SHARE"]).map((w) => w.toUpperCase()).join("   ✦   ") + "   ✦   ";
  const widthPx = unit.length * 21;
  const x = -((t * 150) % widthPx);
  return (
    <div style={{position: "absolute", left: 0, right: 0, bottom: 470, height: 60, overflow: "hidden",
      background: theme.mode === "dark" ? "rgba(0,0,0,0.55)" : "rgba(255,255,255,0.7)", borderTop: `3px solid ${theme.accent}`, borderBottom: `3px solid ${theme.accent}`}}>
      <div style={{whiteSpace: "nowrap", transform: `translateX(${x}px)`, fontSize: 34, fontWeight: 800, lineHeight: "60px", color: theme.accent, letterSpacing: 2}}>
        {unit.repeat(4)}
      </div>
    </div>
  );
};
