import { constants, existsSync, readdirSync, readFileSync, statSync } from "node:fs";
import { join, resolve } from "node:path";
import { compileString, sassNull } from "sass";
import { renderNativeTemplate } from "./native-template.ts";
import { validatePreset } from "./preset-settings.ts";

export interface PackageFile {
  file: string;
  content: string | Buffer;
  executable?: boolean;
}

export function requireSources(input: string, sources: string[]): void {
  const missing = sources.filter((source) => !existsSync(join(input, source)));
  if (missing.length) throw new Error(`Missing theme sources in ${input}:\n${missing.join("\n")}\n`);
}

export function packageAssets(input: string, output: string, routes: Record<string, string>): PackageFile[] {
  requireSources(input, Object.keys(routes));

  return Object.entries(routes).flatMap(([source, destination]) =>
    nativeFiles(join(input, source), join(output, destination)),
  );
}

export function packageTemplates(input: string, output: string, routes: Record<string, string[]>): PackageFile[] {
  requireSources(input, Object.keys(routes));

  return Object.entries(routes).map(([source, [module, file]]) => ({
    file: join(output, file),
    content: renderNativeTemplate(resolve(input, source), resolve(input, module)),
  }));
}

export function nativeFiles(source: string, file: string): PackageFile[] {
  const metadata = statSync(source);
  if (metadata.isFile())
    return [{ file, content: readFileSync(source), executable: Boolean(metadata.mode & constants.S_IXUSR) }];

  return readdirSync(source)
    .sort()
    .flatMap((name) => nativeFiles(join(source, name), join(file, name)));
}

export function renderPreset(folder: string): string {
  const settings = new Map<string, string>();
  compileString('@use "style"; $export: preset-settings(style.$settings);', {
    loadPaths: [resolve(folder)],
    functions: {
      ["preset-settings($settings)"]: ([value]) => {
        for (const [key, entry] of value.assertMap().contents)
          settings.set(key.assertString().text, entry.assertString().text);

        return sassNull;
      },
    },
  });
  validatePreset(settings, folder);

  return Array.from(settings, ([name, text]) => `${name}=${text}\n`).join("");
}
