// Output names match the stylesheets read by Setup.
import { existsSync, mkdirSync, readFileSync, statSync, writeFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { compileString, type StringOptions } from "sass";
import { parseArgs } from "node:util";
import { classicPackage, type PackageFile } from "./classic-package.ts";
import { renderQmlStyle } from "./qml-style.ts";
import { renderSwitcher } from "./switcher-style.ts";

const GTK3 = 3;
const GTK4 = 4;
const GTK_VERSIONS = [GTK3, GTK4] as const;

type GtkVersion = (typeof GTK_VERSIONS)[number];

interface GtkSheet {
  components: string[];
  output: string;
  gtk: GtkVersion;
  large: boolean;
  scaledArt?: boolean;
}

function widgetSheets(component: string, prefix: string): GtkSheet[] {
  return GTK_VERSIONS.flatMap((gtk) =>
    [false, true].map((large) => ({
      components: [component],
      gtk,
      large,
      output: `${prefix}gtk${gtk}${large ? "-120" : ""}`,
    })),
  );
}

interface Renderer {
  override: string;
  importers?: StringOptions<"sync">["importers"];
}

function render(folder: string, components: string[], { override, importers }: Renderer): string {
  const sources = components.flatMap((component) =>
    ["style", override]
      .map((name) => `${component}/${name}`)
      .filter((source) => existsSync(join(folder, source + ".scss"))),
  );
  const stylesheet = sources.map((source, index) => `@use "${source}" as widget${index};`).join("\n");

  return compileString(stylesheet, { loadPaths: [folder], importers }).css + "\n";
}

function renderGtk(folder: string, sheet: GtkSheet): string {
  return render(folder, sheet.components, {
    override: `gtk${sheet.gtk}`,
    importers: [
      {
        canonicalize: (url) => (url === "theme:gtk" ? new URL(url) : null),
        load: () => ({
          contents: `$version: ${sheet.gtk}; $large: ${sheet.large}; $scaled-art: ${sheet.scaledArt ?? false};`,
          syntax: "scss",
        }),
      },
    ],
  });
}

const { positionals, values } = parseArgs({
  allowPositionals: true,
  options: { "separator-output": { type: "string" }, "setup-layout": { type: "string" }, check: { type: "boolean" } },
});
const [input, output, customMenu, customSwitcher] = positionals;

if (!input || !output || !statSync(input).isDirectory()) {
  throw new Error("Usage: node tools/build-theme.ts INPUT_THEME OUTPUT_DIR [--setup-layout classic] [--check]");
}

const layout = values["setup-layout"];
if (layout && layout !== "classic") throw new Error(`Unknown Setup layout: ${layout}`);
const gtkOutput = layout ? join(output, "config/gtk/css") : output;
const menuOutput = customMenu ?? join(output, layout ? "data/plasmashell-menus.qss" : "plasmashell-menus.qss");
const switcherOutput =
  customSwitcher ??
  join(output, layout ? "kwin-tabbox/chicago95/contents/ui/classic/SwitcherStyle.qml" : "SwitcherStyle.qml");
const separatorOutput =
  values["separator-output"] ??
  join(output, layout ? "plasmoids/org.chicago95.tasks/contents/ui/SeparatorStyle.qml" : "SeparatorStyle.qml");

const caption = "widgets/titlebar/caption-button";
const gtkSheets: GtkSheet[] = [
  ...widgetSheets("widgets/button", "buttons-"),
  ...widgetSheets(caption, "").map((sheet) => ({ ...sheet, scaledArt: sheet.gtk === GTK3 && sheet.large })),
  { components: [caption], output: "gtk3-120-inline", gtk: GTK3, large: true },
  { components: ["apps/thunar/widgets/toolbar"], output: "gtk-thunar-nt", gtk: GTK3, large: false },
  {
    components: [
      "entry",
      "dropdown",
      "spin-button",
      "progress-bar",
      "scrollbar",
      "slider",
      "list",
      "text-view",
      "group-box",
      "tabs",
      "status-bar",
      "menu-bar",
      "toolbar",
      "tree-view",
      "table",
    ].map((name) => `widgets/${name}`),
    output: "controls-gtk4-120",
    gtk: GTK4,
    large: true,
  },
];

const supported = gtkSheets
  .map((sheet) => ({
    ...sheet,
    components: sheet.components.filter((component) => existsSync(join(input, component, "style.scss"))),
  }))
  .filter((sheet) => sheet.components.length > 0);

// Finish Sass compilation before publishing any sheet.
const compiled: PackageFile[] = supported.map((sheet) => ({
  file: join(gtkOutput, sheet.output + ".css"),
  content: renderGtk(resolve(input), sheet),
}));
const menu = "apps/plasmashell/widgets/menu";

if (existsSync(join(input, menu, "style.scss"))) {
  compiled.push({ file: menuOutput, content: render(resolve(input), [menu], { override: "qt" }) });
}

const switcher = join(resolve(input), "widgets/window-switcher");

if (existsSync(join(switcher, "style.scss"))) {
  compiled.push({ file: switcherOutput, content: renderSwitcher(switcher) });
}

const separator = join(resolve(input), "widgets/taskbar-separator");

if (existsSync(join(separator, "style.scss"))) {
  const css = renderQmlStyle(separator, "taskbar-separator", (has) => {
    const colors = ["highlight", "shadow"];
    if (has("dot-count"))
      return { colors, pixels: ["height", "grip-top", "dot-pitch", "dot-size"], counts: ["dot-count"] };

    return { colors, pixels: ["line-height", "grip-height", "grip-top", "grip-left"] };
  });
  compiled.push({ file: separatorOutput, content: css });
}

if (layout) compiled.push(...classicPackage(input, output));
if (!compiled.length) throw new Error(`No supported widget styles found in ${input}`);

const changes = compiled.filter(
  ({ file, content }) => !existsSync(file) || !readFileSync(file).equals(Buffer.from(content)),
);
if (values.check && changes.length)
  throw new Error("Theme outputs differ:\n" + changes.map(({ file }) => file).join("\n"));

for (const { file, content } of changes) {
  mkdirSync(dirname(file), { recursive: true });
  writeFileSync(file, content);
}
