import {loadFont as hind} from "@remotion/google-fonts/Hind";
import {loadFont as mukta} from "@remotion/google-fonts/Mukta";
import {loadFont as khand} from "@remotion/google-fonts/Khand";
import {loadFont as baloo} from "@remotion/google-fonts/Baloo2";
import {loadFont as noto} from "@remotion/google-fonts/NotoSansDevanagari";

const opts: any = {weights: ["700"], subsets: ["devanagari", "latin"]};

export const FONTS: Record<string, string> = {
  hind: hind("normal", opts).fontFamily,
  mukta: mukta("normal", opts).fontFamily,
  khand: khand("normal", opts).fontFamily,
  baloo: baloo("normal", opts).fontFamily,
  noto: noto("normal", opts).fontFamily,
};
