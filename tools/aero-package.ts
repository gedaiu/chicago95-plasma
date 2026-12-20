import { join } from "node:path";
import { compile } from "sass";
import assets from "./aero-assets.json" with { type: "json" };
import templates from "./aero-templates.json" with { type: "json" };
import { packageAssets, packageTemplates, renderPreset, type PackageFile } from "./package-files.ts";

const sheets = {
  "widgets/button/style.scss": "aero/gtk/Chicago95Aero/controls.css",
  "widgets/controls/gtk3.scss": "aero/gtk/Chicago95Aero/gtk-3.0/gtk.css",
  "widgets/controls/gtk4.scss": "aero/gtk/Chicago95Aero/gtk-4.0/gtk.css",
  "widgets/controls/gtk4-aero.scss": "aero/gtk/Chicago95Aero/gtk-4.0/aero.css",
  "apps/firefox/style.scss": "aero/firefox-controls.css",
};

export function aeroPackage(input: string, output: string): PackageFile[] {
  return [
    ...packageAssets(input, output, assets),
    ...packageTemplates(input, output, templates),
    ...Object.entries(sheets).map(([source, destination]) => ({
      file: join(output, destination),
      content: compile(join(input, source)).css + "\n",
    })),
    { file: join(output, "looks/aero.conf"), content: renderPreset(join(input, "presets/aero")) },
  ];
}
