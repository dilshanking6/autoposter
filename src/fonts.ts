import {loadFont as poppins} from "@remotion/google-fonts/Poppins";
import {loadFont as montserrat} from "@remotion/google-fonts/Montserrat";
import {loadFont as outfit} from "@remotion/google-fonts/Outfit";
import {loadFont as inter} from "@remotion/google-fonts/Inter";
import {loadFont as lexend} from "@remotion/google-fonts/Lexend";
import {loadFont as jbmono} from "@remotion/google-fonts/JetBrainsMono";

const opts: any = {weights: ["600", "700", "800"], subsets: ["latin"]};

export const FONTS: Record<string, string> = {
  poppins: poppins("normal", opts).fontFamily,
  montserrat: montserrat("normal", opts).fontFamily,
  outfit: outfit("normal", opts).fontFamily,
  inter: inter("normal", opts).fontFamily,
  lexend: lexend("normal", opts).fontFamily,
};
export const MONO = jbmono("normal", {weights: ["500", "700"], subsets: ["latin"]} as any).fontFamily;
