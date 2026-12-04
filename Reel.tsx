import React from "react";
import {AbsoluteFill, Audio, staticFile} from "remotion";
import {ReelProps} from "./types";
import {FONTS} from "./fonts";
import {Background} from "./components/Background";
import {Brand} from "./components/Brand";
import {Captions} from "./components/Captions";
import {Kinetic} from "./templates/Kinetic";
import {Explainer} from "./templates/Explainer";
import {Cinematic} from "./templates/Cinematic";

export const Reel: React.FC<ReelProps> = (props) => {
  const font = FONTS[props.fontKey] ?? FONTS.hind;
  return (
    <AbsoluteFill style={{fontFamily: font, color: props.theme.text, fontWeight: 700}}>
      <Background template={props.template} theme={props.theme} seed={props.seed} />
      {props.template === "kinetic" && <Kinetic {...props} />}
      {props.template === "explainer" && <Explainer {...props} />}
      {props.template === "cinematic" && <Cinematic {...props} />}
      {props.template !== "kinetic" && <Captions scenes={props.scenes} theme={props.theme} />}
      <Brand name={props.channelName} theme={props.theme} />
      <Audio src={staticFile("audio.wav")} />
    </AbsoluteFill>
  );
};
