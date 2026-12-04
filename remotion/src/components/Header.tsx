import React from "react";
import {Img, staticFile} from "remotion";
import {ReelProps, Scene} from "../types";

// Fixed brand area: logo + naam (left), series (right), chapter progress bar (niche)
export const Header: React.FC<{props: ReelProps; scene: Scene}> = ({props, scene}) => {
  const {theme, channelName, series, chapters} = props;
  const cur = Math.max(0, chapters.indexOf(scene.chapter));
  return (
    <div style={{position: "absolute", top: 80, left: 60, right: 60}}>
      <div style={{display: "flex", alignItems: "center", justifyContent: "space-between"}}>
        <div style={{display: "flex", alignItems: "center", gap: 18}}>
          <Img src={staticFile("logo.svg")} style={{width: 84, height: 84, borderRadius: 42, border: `4px solid ${theme.accent}`}} />
          <div style={{fontSize: 40, fontWeight: 800, color: theme.ink}}>{channelName}</div>
        </div>
        <div style={{textAlign: "right"}}>
          <div style={{fontSize: 30, fontWeight: 700, color: theme.ink}}>{series.name}</div>
          <div style={{fontSize: 26, fontWeight: 600, color: theme.muted}}>Part {series.part}</div>
        </div>
      </div>
      <div style={{marginTop: 34, display: "flex", alignItems: "flex-start", justifyContent: "space-between", position: "relative"}}>
        <div style={{position: "absolute", top: 17, left: 40, right: 40, height: 4, background: theme.border + "33"}} />
        {chapters.map((c, i) => {
          const done = i < cur, on = i === cur;
          return (
            <div key={c + i} style={{width: 130, textAlign: "center", position: "relative"}}>
              <div style={{margin: "0 auto", width: 38, height: 38, borderRadius: "50%", display: "flex", alignItems: "center",
                justifyContent: "center", fontSize: 22, fontWeight: 800,
                background: done ? theme.accent3 : on ? theme.accent : theme.mode === "light" ? "#fff" : "#ffffff14",
                color: done || on ? "#fff" : theme.muted, border: `3px solid ${done ? theme.accent3 : on ? theme.accent : theme.muted}`}}>
                {done ? "✓" : i + 1}
              </div>
              <div style={{marginTop: 8, fontSize: 22, fontWeight: on ? 800 : 600, color: on ? theme.ink : theme.muted}}>
                {c.length > 11 ? c.slice(0, 10) + "…" : c}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};
