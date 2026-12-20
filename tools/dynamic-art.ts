import { existsSync, readFileSync } from "node:fs";
import { join } from "node:path";
import routes from "./classic-dynamic-art.json" with { type: "json" };
import type { PackageFile } from "./classic-package.ts";

export function dynamicArt(input: string, output: string): PackageFile[] {
  const sources = Object.entries(routes)
    .map(([name, target]) => {
      const fixed = join(input, name);
      const supplied = existsSync(fixed);

      return { target, supplied, source: supplied ? fixed : fixed.replace(/\.svg$/, ".base.svg") };
    })
    .filter(({ source }) => existsSync(source));

  const roots = ["aurorae/theme", "plasma-style/theme"].filter((root) =>
    sources.some(({ target }) => target.startsWith(root + "/")),
  );

  return [
    ...sources.map(({ source, target }) => ({ file: join(output, target), content: readFileSync(source) })),
    ...roots.map((root) => ({
      file: join(output, root, "fixed-artwork.list"),
      content: sources
        .filter(({ target, supplied }) => supplied && target.startsWith(root + "/"))
        .map(({ target }) => target.slice(root.length + 1) + "\n")
        .sort()
        .join(""),
    })),
  ];
}
