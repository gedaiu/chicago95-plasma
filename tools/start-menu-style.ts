import { compileString, sassNull, SassBoolean, SassNumber, SassString, type Value } from "sass";

const EXPORT = "menu-styles($styles)";

export function renderStartMenu(folder: string): string {
  let styles = "";
  compileString('@use "style"; $export: menu-styles(style.$styles);', {
    loadPaths: [folder],
    functions: {
      [EXPORT]: ([value]) => {
        styles = pythonLiteral(value.assertMap(), 0);

        return sassNull;
      },
    },
  });

  return `"""Classic Start menu measurements generated from widgets/start-menu/style.scss."""\n\nSTYLES = ${styles}\n`;
}

function pythonLiteral(value: Value, depth: number): string {
  if (value === sassNull) return "None";
  if (value instanceof SassBoolean) return value.value ? "True" : "False";
  if (value instanceof SassNumber) return String(value.assertNoUnits().value);
  if (value instanceof SassString) return JSON.stringify(value.text);
  const fields = value.assertMap().contents;
  const indent = "    ".repeat(depth);
  const rows = Array.from(
    fields,
    ([key, entry]) => `${indent}    ${JSON.stringify(key.assertString().text)}: ${pythonLiteral(entry, depth + 1)},`,
  );

  return ["{", ...rows, indent + "}"].join("\n");
}
