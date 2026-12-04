import React from "react";
import {Img, staticFile} from "remotion";
import {Theme} from "../types";
import {outline} from "../utils";

// Logo + channel name hamesha isi fixed jagah (top, Instagram UI ke safe zone me)
export const Brand: React.FC<{name: string; theme: Theme}> = ({name, theme}) => (
  <div style={{position: "absolute", top: 150, left: 0, right: 0, display: "flex",
    alignItems: "center", justifyContent: "center", gap: 22}}>
    <Img src={staticFile("logo.svg")}
      style={{width: 96, height: 96, borderRadius: 48, border: `4px solid ${theme.accent}`}} />
    <div style={{fontSize: 50, letterSpacing: 1, textShadow: outline(3)}}>{name}</div>
  </div>
);
