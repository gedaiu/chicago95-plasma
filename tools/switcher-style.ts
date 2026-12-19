import { compileString, sassNull, SassString, type SassMap } from "sass";

const RGB_MAX = 255;
const EXPORT_FUNCTION = "switcher-properties($variables)";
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
  let properties: string[] = [];
  compileString('@use "sass:meta"; @use "style"; $export: switcher-properties(meta.module-variables("style"));', {
    loadPaths: [folder],
    functions: {
      [EXPORT_FUNCTION]: ([variables]) => {
        properties = switcherProperties(variables.assertMap());

        return sassNull;
      },
    },
  });

  return ["import QtQuick", "", "QtObject {", ...properties, "}", ""].join("\n");
}

function switcherProperties(variables: SassMap): string[] {
  function required(key: string) {
    const value = variables.contents.get(new SassString(key));
    if (!value) throw new Error(`Missing window-switcher variable $${key}`);

    return value;
  }

  const supplied = (key: string) => variables.contents.has(new SassString(key));
  const colorKeys = [...BASE_COLORS, ...EXTRA_COLORS.filter(supplied)];
  const colors = colorKeys.map((key) => {
    const color = required(key).assertColor(key).toSpace("rgb");
    const channels = (["red", "green", "blue"] as const).map((name) => color.channel(name) / RGB_MAX);

    return property(key, "color", `Qt.rgba(${[...channels, color.alpha].join(", ")})`);
  });
  const dimensions = [...PIXEL_DIMENSIONS, ...EXTRA_DIMENSIONS.filter(supplied)].map((key) => {
    const pixels = required(key).assertNumber(key).assertUnit("px", key).assertInt(key);
    if (pixels < 0) throw new Error(`$${key} must be nonnegative`);

    return property(key, "int", pixels);
  });
  const columns = required("per-row").assertNumber("per-row").assertNoUnits().assertInt();
  if (columns < 1) throw new Error("$per-row must be positive");

  return [
    ...colors,
    ...dimensions,
    property("per-row", "int", columns),
    property("caption-font", "string", JSON.stringify(required("caption-font").assertString().text)),
  ];
}

function property(key: string, type: string, literal: string | number): string {
  const name = key.replace(/-([a-z0-9])/g, (match: string) => match.slice(1).toUpperCase());

  return `    readonly property ${type} ${name}: ${literal}`;
}
