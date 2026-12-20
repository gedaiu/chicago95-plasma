import { readFileSync } from "node:fs";
import { dirname, basename } from "node:path";
import { compileString, sassNull, SassColor, SassNumber, SassString, type Value } from "sass";

const EXPORT = "native-settings($settings)";
const COLOR_BASE = 16;
const BYTE_MAX = 255;

export function renderNativeTemplate(template: string, module: string): string {
  const source = readFileSync(template, "utf8");
  let rendered = "";
  compileString(
    `@use "sass:meta"; @use "${basename(module)}" as theme; $export: native-settings(meta.module-variables("theme"));`,
    {
      loadPaths: [dirname(module)],
      functions: {
        [EXPORT]: ([settings]) => {
          const variables = settings.assertMap().contents;
          rendered = source.replace(/\{\{([a-z][a-z0-9-]*)\}\}/g, (token, key: string) => {
            const value = variables.get(new SassString(key));
            if (!value) throw new Error(`Missing $${key} for ${token} in ${template}`);

            return nativeLiteral(value, key);
          });

          return sassNull;
        },
      },
    },
  );

  return rendered;
}

function nativeLiteral(value: Value, key: string): string {
  if (value instanceof SassString) return JSON.stringify(value.text);

  if (value instanceof SassNumber) return nativeNumber(value, key);
  if (!(value instanceof SassColor)) throw new Error(`Unsupported native value for $${key}`);
  const color = value.toSpace("rgb");
  const channels = (["red", "green", "blue"] as const).map((channel) => color.channel(channel));
  const bytes = color.alpha === 1 ? channels : [color.alpha * BYTE_MAX, ...channels];

  return JSON.stringify("#" + bytes.map((byte) => Math.round(byte).toString(COLOR_BASE).padStart(2, "0")).join(""));
}

function nativeNumber(number: SassNumber, key: string): string {
  if (number.hasUnits && !number.hasUnit("px")) throw new Error(`$${key} needs a unitless number or pixels`);

  return String(number.value);
}
