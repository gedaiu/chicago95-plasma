import { renderQmlStyle } from "./qml-style.ts";

const PIXEL_DIMENSIONS = [
  "frame",
  "outer-border-width",
  "side-pad",
  "top-pad",
  "icon-size",
  "icon-cell",
  "minimum-width",
  "caption-gap",
  "caption-height",
  "bottom-pad",
  "caption-size",
];

const BASE_COLORS = ["face", "selection", "outer-border", "inner-border", "caption-color"];
const EXTRA_COLORS = [
  "shadow",
  "dark-2000",
  "gradient-middle",
  "gradient-bottom",
  "glass-highlight",
  "selection-border",
  "caption-shadow",
];
const EXTRA_DIMENSIONS = ["preview-inset", "caption-inset", "corner-radius", "selection-radius"];

export function renderSwitcher(folder: string): string {
  return renderQmlStyle(folder, "window-switcher", () => ({
    colors: BASE_COLORS,
    pixels: PIXEL_DIMENSIONS,
    optionalColors: EXTRA_COLORS,
    optionalPixels: EXTRA_DIMENSIONS,
    counts: ["per-row"],
    strings: ["caption-font"],
  }));
}
