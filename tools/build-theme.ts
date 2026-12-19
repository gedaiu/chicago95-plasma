// The filenames are the interface used by the Classic GTK installers.
import { existsSync, mkdirSync, statSync, writeFileSync } from "node:fs";
import { join, resolve } from "node:path";
import { compileString } from "sass";

const GTK3 = 3;
const GTK4 = 4;
const GTK_VERSIONS = [GTK3, GTK4] as const;

type GtkVersion = (typeof GTK_VERSIONS)[number];

interface Sheet {
  component: string;
  output: string;
  gtk: GtkVersion;
  large: boolean;
  scaledArt?: boolean;
}

function widgetSheets(component: string, prefix: string): Sheet[] {
  return GTK_VERSIONS.flatMap((gtk) =>
    [false, true].map((large) => ({
      component,
      gtk,
      large,
      output: `${prefix}gtk${gtk}${large ? "-120" : ""}`,
    })),
  );
}

const caption = "widgets/titlebar/caption-button";
const sheets: Sheet[] = [
  ...widgetSheets("widgets/button", "buttons-"),
  ...widgetSheets(caption, "").map((sheet) => ({ ...sheet, scaledArt: sheet.gtk === GTK3 && sheet.large })),
  { component: caption, output: "gtk3-120-inline", gtk: GTK3, large: true },
  { component: "apps/thunar/widgets/toolbar", output: "gtk-thunar-nt", gtk: GTK3, large: false },
];

function render(folder: string, sheet: Sheet): string {
  const sources = ["style", `gtk${sheet.gtk}`].filter((name) => existsSync(join(folder, name + ".scss")));
  const stylesheet = sources.map((name) => `@use "${name}";`).join("\n");

  return (
    compileString(stylesheet, {
      loadPaths: [folder],
      importers: [
        {
          canonicalize: (url) => (url === "theme:gtk" ? new URL(url) : null),
          load: () => ({
            contents: `$version: ${sheet.gtk}; $large: ${sheet.large}; $scaled-art: ${sheet.scaledArt ?? false};`,
            syntax: "scss",
          }),
        },
      ],
    }).css + "\n"
  );
}

const [input, output] = process.argv.slice(2);

if (!input || !output || !statSync(input).isDirectory()) {
  throw new Error("Usage: node tools/build-theme.ts INPUT_THEME OUTPUT_CSS");
}

const supported = sheets.filter(({ component }) => existsSync(join(input, component, "style.scss")));
if (!supported.length) throw new Error(`No supported GTK widget styles found in ${input}`);

// Finish Sass compilation before publishing any sheet.
const compiled = supported.map((sheet) => ({
  file: join(output, sheet.output + ".css"),
  css: render(resolve(input, sheet.component), sheet),
}));
mkdirSync(output, { recursive: true });
for (const { file, css } of compiled) writeFileSync(file, css);
