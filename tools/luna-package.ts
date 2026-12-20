import { execFileSync } from "node:child_process";
import { mkdirSync, mkdtempSync, readFileSync, rmSync, symlinkSync, writeFileSync, existsSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import assets from "./luna-assets.json" with { type: "json" };
import templates from "./luna-templates.json" with { type: "json" };
import artwork from "./luna-artwork.json" with { type: "json" };
import { nativeFiles, packageAssets, packageTemplates, renderPreset, type PackageFile } from "./package-files.ts";

const GENERATORS = [
  "aurorae/make_luna_aurorae.py",
  "kvantum/make_luna_kvantum.py",
  "gtk/make_luna_gtk.py",
  "plasma-style/make_luna_plasmastyle.py",
];

export function lunaPackage(input: string, output: string): PackageFile[] {
  const stage = mkdtempSync(join(tmpdir(), "luna-build-"));

  try {
    for (const { file, content } of lunaSources(input, stage)) {
      mkdirSync(dirname(file), { recursive: true });
      writeFileSync(file, content);
    }

    // The existing vector renderers share GTK geometry and bevel functions with Classic.
    for (const folder of ["lib", "aurorae"]) {
      symlinkSync(resolve(import.meta.dirname, "../runtime", folder), join(stage, folder), "dir");
    }

    for (const script of GENERATORS) {
      execFileSync("python3", ["-B", join(stage, "luna", script)], { stdio: ["ignore", "pipe", "pipe"] });
    }

    return ["luna", "looks", "data", "config", "sddm", "plasmoids"].flatMap((folder) =>
      nativeFiles(join(stage, folder), join(output, folder)),
    );
  } finally {
    rmSync(stage, { recursive: true, force: true });
  }
}

function lunaSources(input: string, stage: string): PackageFile[] {
  const fixedArt = Object.fromEntries(
    Object.entries(artwork)
      .filter(([source]) => existsSync(join(input, source)))
      .map(([source, destination]) => [destination, readFileSync(join(input, source), "utf8")]),
  );
  const flag = readFileSync(join(input, "screens/shared/artwork/windows-xp-flag.svg"));

  return [
    ...packageAssets(input, stage, assets),
    ...packageAssets(resolve(import.meta.dirname, "../themes/classic"), stage, {
      "sounds/WindowsXP": "data/sound-themes/WindowsXP",
    }),
    ...packageTemplates(input, stage, templates),
    { file: join(stage, "luna/artwork.json"), content: JSON.stringify(fixedArt, null, 2) + "\n" },
    { file: join(stage, "luna/plasmoids/org.chicago95.start/contents/images/windows-xp-flag.svg"), content: flag },
    { file: join(stage, "looks/luna.conf"), content: renderPreset(join(input, "presets/luna")) },
  ];
}
