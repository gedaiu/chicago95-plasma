import { existsSync, readFileSync } from "node:fs";
import { join, resolve } from "node:path";
import { compileString } from "sass";
import destinations from "./classic-assets.json" with { type: "json" };

import templates from "./classic-templates.json" with { type: "json" };
import { dynamicArt } from "./dynamic-art.ts";
import { packageAssets, packageTemplates, renderPreset, type PackageFile } from "./package-files.ts";

import { renderStartMenu } from "./start-menu-style.ts";

const PRESETS = ["1995", "1998", "2000", "2001"];
const STYLES: Record<string, string[]> = {
  "config/gtk-progress-classic.css": ["widgets/progress-bar/gtk-base"],
  "config/gtk-frames-classic.css": [
    "widgets/group-box/gtk-base",
    "widgets/separator/gtk",
    "widgets/message-dialog/style",
  ],
  "config/gtk-toolbar-icons-gtk3.css": ["widgets/toolbar-icon/gtk3"],
  "config/gtk-toolbar-icons.css": ["widgets/toolbar-icon/gtk4"],
  "config/gtk-thunar-win95.css": ["apps/thunar/widgets/toolbar/1995"],
  "config/gtk-thunar-win98.css": ["apps/thunar/widgets/toolbar/1998"],
  "config/gtk-thunar-win2000.css": ["apps/thunar/widgets/toolbar/2000"],
  "config/gtk-thunar-nt-menuband.css.in": ["apps/thunar/widgets/menu-bar/nt-120"],
  "config/gtk-thunar-tahoma-120.css.in": ["apps/thunar/widgets/menu-bar/tahoma-120"],
  "config/gtk-3.0/gtk.css": ["apps/thunar/widgets/location-toolbar/style"],
};

export function classicPackage(input: string, output: string): PackageFile[] {
  const assets = packageAssets(input, output, destinations);
  const palette = join(input, "desktop/Chicago95.colors");
  if (existsSync(palette))
    assets.push({ file: join(output, "plasma-style/theme/colors"), content: readFileSync(palette) });
  const menu = resolve(input, "widgets/start-menu");
  if (existsSync(join(menu, "style.scss")))
    assets.push({ file: join(output, "lib/classic_start_menu.py"), content: renderStartMenu(menu) });
  const presets = PRESETS.filter((year) => existsSync(join(input, "presets", year, "style.scss")));

  return [
    ...assets,
    ...dynamicArt(input, output),
    ...packageTemplates(input, output, templates),
    ...presets.map((year) => ({
      file: join(output, "looks", year + ".conf"),
      content: renderPreset(join(input, "presets", year)),
    })),
    ...gtkSheets(input, output),
  ];
}

function gtkSheets(input: string, output: string): PackageFile[] {
  const sheets = Object.entries(STYLES)
    .map(([file, modules]) => ({
      file: join(output, file),
      modules: modules.filter((source) => existsSync(join(input, source + ".scss"))),
    }))
    .filter((sheet) => sheet.modules.length);

  return sheets.map(({ file, modules }) => ({
    file,
    content:
      compileString(modules.map((source, index) => `@use "${source}" as part${index};`).join("\n"), {
        loadPaths: [resolve(input)],
      }).css + "\n",
  }));
}
