import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import {
  cpSync,
  existsSync,
  mkdirSync,
  mkdtempSync,
  readFileSync,
  readdirSync,
  statSync,
  rmSync,
  writeFileSync,
} from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { it } from "node:test";
import { renderPreset } from "../tools/package-files.ts";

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

it("builds all four Classic presets and leaves XP artwork to Luna", (test) => {
  const root = mkdtempSync(join(tmpdir(), "classic-package-"));
  test.after(() => rmSync(root, { force: true, recursive: true }));
  const output = join(root, "setup");
  execFileSync(process.execPath, ["tools/build-theme.ts", "themes/classic", output, "--setup-layout", "classic"]);

  for (const year of ["1995", "1998", "2000", "2001"]) {
    const preset = `looks/${year}.conf`;
    assert.equal(readFileSync(join(output, preset), "utf8"), readFileSync(join("runtime", preset), "utf8"));
  }

  for (const year of ["1995", "1998", "2000"]) {
    const icon = `data/desktop-icons/native/${year}/computer.png`;
    assert.deepEqual(readFileSync(join(output, icon)), readFileSync(join("runtime", icon)));
  }

  for (const file of [
    "data/desktop-icons/native/2001/computer.png",
    "data/wallpapers/Bliss.png",
    "data/control-panel/xp-go.svg",
  ]) {
    assert.ok(!existsSync(join(output, file)), file);
  }
});

it("keeps supplied task button artwork when Setup redraws the Plasma palette", (test) => {
  const root = mkdtempSync(join(tmpdir(), "classic-task-art-"));
  test.after(() => rmSync(root, { force: true, recursive: true }));
  const theme = join(root, "theme");
  const button = join(theme, "widgets/task-button");
  const output = join(root, "setup");
  const art =
    '<svg xmlns="http://www.w3.org/2000/svg"><rect id="normal-center" width="8" height="8" fill="#334455"/></svg>\n';
  cpSync("themes/classic", theme, { recursive: true });
  writeFileSync(join(button, "plasma.svg"), art);
  execFileSync(process.execPath, ["tools/build-theme.ts", theme, output, "--setup-layout", "classic"]);
  const plasma = join(output, "plasma-style/theme");
  execFileSync("python3", ["runtime/plasma-style/make_chicago95_plasmastyle.py", "--out", plasma, "--face", "#abcdef"]);
  assert.equal(readFileSync(join(plasma, "widgets/tasks.svg"), "utf8"), art);
});

it("builds the Luna preset, login, lock, splash and boot screens for Setup", (test) => {
  const root = mkdtempSync(join(tmpdir(), "luna-package-"));
  test.after(() => rmSync(root, { force: true, recursive: true }));
  execFileSync(process.execPath, ["tools/build-theme.ts", "themes/luna", root, "--setup-layout", "luna"]);

  for (const file of [
    "looks/luna.conf",
    "data/wallpapers/Bliss.png",
    "data/sound-themes/WindowsXP/index.theme",
    "data/desktop-icons/native/2001/computer.png",
    "luna/sddm/LunaLogin.qml",
    "luna/lockscreen/LunaLockScreen.qml",
    "luna/splash/LunaSplash.qml",
    "luna/plymouth/Chicago95-XP/Chicago95-XP.script",
    "luna/plymouth/Chicago95-XP/logo@2x.png",
    "luna/gtk/Chicago95Luna/gtk-3.0/gtk.css",
    "luna/kvantum/Chicago95Luna/Chicago95Luna.svg",
    "luna/plasma-style/theme/widgets/tasks.svg",
    "luna/aurorae/theme/close-120.svg",
  ]) {
    assert.deepEqual(readFileSync(join(root, file)), readFileSync(join("runtime", file)), file);
  }
});

it("carries a custom greeter color and a 36 Hz Plymouth animation into the native Luna screens", (test) => {
  const root = mkdtempSync(join(tmpdir(), "luna-screen-styles-"));
  test.after(() => rmSync(root, { force: true, recursive: true }));
  const input = join(root, "input");
  const output = join(root, "output");
  cpSync("themes/luna", input, { recursive: true });
  writeFileSync(join(input, "screens/login/style.scss"), "$sky-color: #123456; $band-color: #00309c;");
  writeFileSync(join(input, "screens/boot/style.scss"), "$refresh-rate: 36;");
  execFileSync(process.execPath, ["tools/build-theme.ts", input, output, "--setup-layout", "luna"]);
  assert.match(readFileSync(join(output, "luna/sddm/LunaLogin.qml"), "utf8"), /skyBlue: "#123456"/);
  assert.match(
    readFileSync(join(output, "luna/plymouth/Chicago95-XP/Chicago95-XP.script"), "utf8"),
    /SetRefreshRate\(36\)/,
  );
});

it("packages the combined setup with Classic effects, panel, switcher, splash and boot service used by Setup", (test) => {
  const root = mkdtempSync(join(tmpdir(), "classic-components-"));
  test.after(() => rmSync(root, { force: true, recursive: true }));
  execFileSync(process.execPath, ["tools/build-theme.ts", "themes/classic", root, "--setup-layout", "classic"]);
  execFileSync(process.execPath, ["tools/build-theme.ts", "themes/luna", root, "--setup-layout", "luna"]);
  execFileSync(process.execPath, ["tools/build-theme.ts", "themes/aero", root, "--setup-layout", "aero"]);
  const packages = ["kwin-effects", "kwin-scripts", "kwin-tabbox", "plasmoids", "plymouth", "splash"];
  const files = packages.flatMap((folder) => {
    const base = join("runtime", folder);

    return readdirSync(base, { recursive: true, encoding: "utf8" })
      .filter((name) => statSync(join(base, name)).isFile() && !name.endsWith(".md") && !name.includes("__pycache__"))
      .map((name) => join(folder, name));
  });

  for (const file of files) {
    assert.deepEqual(readFileSync(join(root, file)), readFileSync(join("runtime", file)), file);
  }
});

it("builds an Aero greeter with a custom background and an executable native installer", (test) => {
  const root = mkdtempSync(join(tmpdir(), "aero-setup-"));
  test.after(() => rmSync(root, { force: true, recursive: true }));
  const input = join(root, "input");
  cpSync("themes/aero", input, { recursive: true });
  const login = join(input, "screens/login");
  mkdirSync(login, { recursive: true });
  writeFileSync(join(login, "style.scss"), "$background: #123456;");
  const output = join(root, "output");
  execFileSync(process.execPath, ["tools/build-theme.ts", input, output, "--setup-layout", "aero"]);
  assert.match(readFileSync(join(output, "sddm/Chicago95Plasma/AeroLogin.qml"), "utf8"), /color: "#123456"/);
  assert.ok(statSync(join(output, "aero/build-native.sh")).mode & 0o100);
  assert.equal(readFileSync(join(output, "looks/aero.conf"), "utf8"), readFileSync("runtime/looks/aero.conf", "utf8"));
});

function presetFolder(test, edit) {
  const root = mkdtempSync(join(tmpdir(), "preset-"));
  test.after(() => rmSync(root, { force: true, recursive: true }));
  cpSync("themes/classic/presets", root, { recursive: true });
  const style = join(root, "1998/style.scss");
  writeFileSync(style, edit(readFileSync(style, "utf8")));

  return join(root, "1998");
}

it("rejects the unknown setting TITEL_ACTIVE in a preset", (test) => {
  const folder = presetFolder(test, (style) => style.replace('"TITLE_ACTIVE"', '"TITEL_ACTIVE"'));
  assert.throws(() => renderPreset(folder), new Error(`Unknown preset setting TITEL_ACTIVE in ${folder}`));
});

it("rejects a preset that leaves out SOUND_THEME", (test) => {
  const folder = presetFolder(test, (style) =>
    style
      .replace("classic.$settings", 'map.remove(classic.$settings, "SOUND_THEME")')
      .replace(/"SOUND_THEME": [^\n]*\n/, ""),
  );
  assert.throws(() => renderPreset(folder), new Error(`Missing preset setting SOUND_THEME in ${folder}`));
});

for (const [setting, value] of [
  ["DECORATION", "klassic"],
  ["BOOT_STYLE", "9"],
  ["ICONS", "se99"],
  ["BACKGROUND_FILL", "zoom"],
  ["BEVEL", "1998"],
  ["TASK_GROUPING", "sometimes"],
  ["ANIM_MINIMIZE", "wobble"],
  ["ANIM_MAXIMIZE", "magiclamp"],
  ["LOGIN_LOGO", "banana"],
  ["TITLE_ACTIVE", "notacolour"],
  ["TITLE_INACTIVE", "#808080,#C0C0C0,#FFFFFF"],
  ["BANNER_BG", "#00007B@"],
  ["BANNER_FG", "#FFF"],
  ["BACKGROUND_COLOR", "teal"],
  ["FACE", "192,192"],
  ["SELECTION", "#000080"],
]) {
  it(`rejects ${value} as the ${setting} of a preset`, (test) => {
    const folder = presetFolder(
      test,
      (style) => `${style}$settings: map.merge($settings, ("${setting}": "${value}"));\n`,
    );
    assert.throws(() => renderPreset(folder), new Error(`Invalid preset setting ${setting}=${value} in ${folder}`));
  });
}

it("renders the 38 settings of the 1998 preset with its two title colors", (test) => {
  const settings = renderPreset(presetFolder(test, (style) => style)).split("\n");
  assert.equal(settings.length, 39);
  assert.ok(settings.includes("TITLE_ACTIVE=#000080,#1084D0"));
});

for (const source of [
  "desktop/Chicago95.colors",
  "presets/2000/style.scss",
  "widgets/taskbar-separator/style.scss",
  "widgets/scrollbar/style.scss",
  "widgets/start-menu/style.scss",
  "apps/thunar/widgets/toolbar/1998.scss",
  "widgets/start-button/StartButton.qml.in",
]) {
  it(`fails the Classic Setup build naming the missing ${source}`, (test) => {
    const root = mkdtempSync(join(tmpdir(), "classic-missing-"));
    test.after(() => rmSync(root, { force: true, recursive: true }));
    const theme = join(root, "theme");
    cpSync("themes/classic", theme, { recursive: true });
    rmSync(join(theme, source));
    const build = () =>
      execFileSync(
        process.execPath,
        ["tools/build-theme.ts", theme, join(root, "setup"), "--setup-layout", "classic"],
        {
          stdio: "pipe",
        },
      );
    assert.throws(build, ({ stderr }) => String(stderr).includes(`Missing theme sources in ${theme}:\n${source}\n`));
    assert.ok(!existsSync(join(root, "setup")));
  });
}

it("prints only the message when the Setup layout klassic is unknown", () => {
  const build = () =>
    execFileSync(process.execPath, ["tools/build-theme.ts", "themes/classic", tmpdir(), "--setup-layout", "klassic"], {
      stdio: "pipe",
    });
  assert.throws(build, ({ status, stderr }) => status === 1 && String(stderr) === "Unknown Setup layout: klassic\n");
});
