import { existsSync, readdirSync, readFileSync, statSync } from "node:fs";
import { join, resolve } from "node:path";
import { compileString, sassNull } from "sass";
import { renderNativeTemplate } from "./native-template.ts";

export interface PackageFile {
  file: string;
  content: string | Buffer;
  executable?: boolean;
}

export function packageAssets(input: string, output: string, routes: Record<string, string>): PackageFile[] {
  return Object.entries(routes)
    .filter(([source]) => existsSync(join(input, source)))
    .flatMap(([source, destination]) => nativeFiles(join(input, source), join(output, destination)));
}

export function packageTemplates(input: string, output: string, routes: Record<string, string[]>): PackageFile[] {
  return Object.entries(routes)
    .filter(([source]) => existsSync(join(input, source)))
    .map(([source, [module, file]]) => ({
      file: join(output, file),
      content: renderNativeTemplate(resolve(input, source), resolve(input, module)),
    }));
}

export function nativeFiles(source: string, file: string): PackageFile[] {
  const metadata = statSync(source);
  if (metadata.isFile()) return [{ file, content: readFileSync(source), executable: Boolean(metadata.mode & 0o100) }];

  return readdirSync(source)
    .sort()
    .flatMap((name) => nativeFiles(join(source, name), join(file, name)));
}

export function renderPreset(folder: string): string {
  let settings = "";
  compileString('@use "style"; $export: preset-settings(style.$settings);', {
    loadPaths: [resolve(folder)],
    functions: {
      ["preset-settings($settings)"]: ([value]) => {
        settings = Array.from(value.assertMap().contents, ([key, entry]) => {
          const name = key.assertString().text;
          const text = entry.assertString().text;
          if (!/^[A-Z][A-Z0-9_]*$/.test(name) || /[\r\n\0]/.test(text))
            throw new Error(`Invalid preset setting ${name}`);

          return `${name}=${text}\n`;
        }).join("");

        return sassNull;
      },
    },
  });

  return settings;
}
