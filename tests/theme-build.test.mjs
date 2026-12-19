import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { it } from "node:test";

it("builds four GTK button sheets from a button folder with one GTK 3 override", (test) => {
  const root = mkdtempSync(join(tmpdir(), "theme-build-"));
  test.after(() => rmSync(root, { force: true, recursive: true }));
  const button = join(root, "theme/widgets/button");
  const output = join(root, "css");
  mkdirSync(button, { recursive: true });
  writeFileSync(join(button, "style.scss"), "button { padding: 2px; }");
  writeFileSync(join(button, "gtk3.scss"), "button { margin: 1px; }");
  execFileSync(process.execPath, ["tools/build-theme.ts", join(root, "theme"), output]);
  assert.deepEqual(readdirSync(output).sort(), [
    "buttons-gtk3-120.css",
    "buttons-gtk3.css",
    "buttons-gtk4-120.css",
    "buttons-gtk4.css",
  ]);
  assert.match(readFileSync(join(output, "buttons-gtk3-120.css"), "utf8"), /padding: 2px;[^]*margin: 1px;/);
  assert.doesNotMatch(readFileSync(join(output, "buttons-gtk4.css"), "utf8"), /margin/);
});

it("combines entry and scrollbar into the GTK 4 120 DPI sheet in cascade order", (test) => {
  const root = mkdtempSync(join(tmpdir(), "theme-controls-"));
  test.after(() => rmSync(root, { force: true, recursive: true }));
  const theme = join(root, "theme");
  const output = join(root, "css");

  for (const widget of ["scrollbar", "entry"]) {
    const folder = join(theme, "widgets", widget);
    mkdirSync(folder, { recursive: true });
    writeFileSync(join(folder, "style.scss"), `${widget} { padding: 1px; }`);
  }

  execFileSync(process.execPath, ["tools/build-theme.ts", theme, output]);
  assert.deepEqual(readdirSync(output), ["controls-gtk4-120.css"]);
  assert.equal(
    readFileSync(join(output, "controls-gtk4-120.css"), "utf8"),
    "entry {\n  padding: 1px;\n}\n\nscrollbar {\n  padding: 1px;\n}\n",
  );
});

it("builds a Plasma QMenu sheet from the app menu folder and its Qt override", (test) => {
  const root = mkdtempSync(join(tmpdir(), "theme-qt-menu-"));
  test.after(() => rmSync(root, { force: true, recursive: true }));
  const theme = join(root, "theme");
  const folder = join(theme, "apps/plasmashell/widgets/menu");
  const output = join(root, "compiled");
  mkdirSync(folder, { recursive: true });
  writeFileSync(join(folder, "style.scss"), "QMenu { padding: 2px; }");
  writeFileSync(join(folder, "qt.scss"), "QMenu::item:selected { color: navy; }");
  execFileSync(process.execPath, ["tools/build-theme.ts", theme, output]);
  assert.deepEqual(readdirSync(output), ["plasmashell-menus.qss"]);
  assert.match(readFileSync(join(output, "plasmashell-menus.qss"), "utf8"), /padding: 2px;[^]*QMenu::item:selected/);
});

it("reports the missing icon-size when a KWin switcher style omits it", (test) => {
  const root = mkdtempSync(join(tmpdir(), "theme-switcher-"));
  test.after(() => rmSync(root, { force: true, recursive: true }));
  const theme = join(root, "theme");
  const folder = join(theme, "widgets/window-switcher");
  mkdirSync(folder, { recursive: true });
  const source = readFileSync("themes/luna/widgets/window-switcher/style.scss", "utf8");
  writeFileSync(join(folder, "style.scss"), source.replace(/^\$icon-size:.*$/m, ""));
  assert.throws(
    () => execFileSync(process.execPath, ["tools/build-theme.ts", theme, join(root, "out")], { stdio: "pipe" }),
    /icon-size/,
  );
});

it("builds a dotted Plasma taskbar separator with three 4px dots", (test) => {
  const root = mkdtempSync(join(tmpdir(), "theme-separator-"));
  test.after(() => rmSync(root, { force: true, recursive: true }));
  const theme = join(root, "theme");
  const folder = join(theme, "widgets/taskbar-separator");
  const output = join(root, "compiled");
  mkdirSync(folder, { recursive: true });
  writeFileSync(
    join(folder, "style.scss"),
    `
$dot-count: 3;
$dot-size: 4px;
$dot-pitch: 5px;
$grip-top: 6px;
$height: 30px;
$highlight: white;
$shadow: black;
`,
  );
  execFileSync(process.execPath, ["tools/build-theme.ts", theme, output]);
  const style = readFileSync(join(output, "SeparatorStyle.qml"), "utf8");
  assert.match(style, /readonly property int dotCount: 3\b/);
  assert.match(style, /readonly property int dotSize: 4\b/);
});
