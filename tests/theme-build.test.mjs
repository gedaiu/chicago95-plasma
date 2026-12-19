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
