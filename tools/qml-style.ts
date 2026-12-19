import { compileString, sassNull, SassString, type SassMap } from "sass";

const RGB_MAX = 255;
const EXPORT_FUNCTION = "qml-properties($variables)";

interface Fields {
  colors: string[];
  pixels: string[];
  counts?: string[];
  strings?: string[];
  optionalColors?: string[];
  optionalPixels?: string[];
}

type Schema = (has: (key: string) => boolean) => Fields;

export function renderQmlStyle(folder: string, widget: string, schema: Schema): string {
  let properties: string[] = [];
  compileString('@use "sass:meta"; @use "style"; $export: qml-properties(meta.module-variables("style"));', {
    loadPaths: [folder],
    functions: {
      [EXPORT_FUNCTION]: ([variables]) => {
        properties = qmlProperties(variables.assertMap(), widget, schema);

        return sassNull;
      },
    },
  });

  return ["import QtQuick", "", "QtObject {", ...properties, "}", ""].join("\n");
}

function qmlProperties(variables: SassMap, widget: string, schema: Schema): string[] {
  function required(key: string) {
    const value = variables.contents.get(new SassString(key));
    if (!value) throw new Error(`Missing ${widget} variable $${key}`);

    return value;
  }

  const has = (key: string) => variables.contents.has(new SassString(key));
  const fields = schema(has);
  const colors = [...fields.colors, ...(fields.optionalColors ?? []).filter(has)].map((key) => {
    const color = required(key).assertColor(key).toSpace("rgb");
    const channels = (["red", "green", "blue"] as const).map((name) => color.channel(name) / RGB_MAX);

    return property(key, "color", `Qt.rgba(${[...channels, color.alpha].join(", ")})`);
  });
  const dimensions = [...fields.pixels, ...(fields.optionalPixels ?? []).filter(has)].map((key) => {
    const pixels = required(key).assertNumber(key).assertUnit("px", key).assertInt(key);
    if (pixels < 0) throw new Error(`$${key} must be nonnegative`);

    return property(key, "int", pixels);
  });
  const counts = (fields.counts ?? []).map((key) => {
    const count = required(key).assertNumber(key).assertNoUnits().assertInt();
    if (count < 1) throw new Error(`$${key} must be positive`);

    return property(key, "int", count);
  });
  const strings = (fields.strings ?? []).map((key) =>
    property(key, "string", JSON.stringify(required(key).assertString().text)),
  );

  return [...colors, ...dimensions, ...counts, ...strings];
}

function property(key: string, type: string, literal: string | number): string {
  const name = key.replace(/-([a-z0-9])/g, (match: string) => match.slice(1).toUpperCase());

  return `    readonly property ${type} ${name}: ${literal}`;
}
