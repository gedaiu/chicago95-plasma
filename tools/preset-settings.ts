import { readFileSync } from "node:fs";
import choices from "../runtime/setup/choices.json" with { type: "json" };

const animationChoices = readFileSync(new URL("../runtime/setup/animations.conf", import.meta.url), "utf8")
  .split(/\r?\n/)
  .filter((line) => line.startsWith("CHOICE|"))
  .map((line) => line.split("|"));

function animationValues(setting: string): Set<string> {
  return new Set(animationChoices.filter(([, key]) => key === setting).map(([, , value]) => value));
}

const COLOR = "#[0-9A-Fa-f]{6}";
const CHANNEL = "\\d{1,3}";
const ONE_COLOR = new RegExp(`^${COLOR}$`);
const ONE_OR_TWO_COLORS = new RegExp(`^${COLOR}(,${COLOR})?$`);
const GRADIENT_STOPS = new RegExp(`^${COLOR}(@\\d+)?(,${COLOR}(@\\d+)?)*$`);
const OPTIONAL_RGB = new RegExp(`^(${CHANNEL},${CHANNEL},${CHANNEL})?$`);

const ANY = /^[^\r\n\0]*$/;
const SETTINGS: Record<string, RegExp | Set<string>> = {
  ...Object.fromEntries(
    Object.entries(choices).map(([key, options]) => [key, new Set(options.map(({ value }) => value))] as const),
  ),
  FACE: OPTIONAL_RGB,
  SELECTION: OPTIONAL_RGB,
  TITLE_ACTIVE: ONE_OR_TWO_COLORS,
  TITLE_INACTIVE: ONE_OR_TWO_COLORS,
  BANNER_BG: GRADIENT_STOPS,
  BANNER_FG: ONE_COLOR,
  BANNER_TEXT: ANY,
  LOGIN_TITLE: ANY,
  LOGIN_MESSAGE: ANY,
  EDITION: ANY,
  TAGLINE: ANY,
  COMPANY: ANY,
  SPLASH_IMAGE: ANY,
  LOADING_TEXT: ANY,
  LOADING_FOOTER: ANY,
  SOUND_THEME: ANY,
  BACKGROUND_COLOR: ONE_COLOR,
  BACKGROUND_IMAGE: ANY,
  ANIM_MINIMIZE: animationValues("ANIM_MINIMIZE"),
  ANIM_MAXIMIZE: animationValues("ANIM_MAXIMIZE"),
};

export function validatePreset(settings: Map<string, string>, folder: string): void {
  const unknown = [...settings.keys()].find((name) => !Object.hasOwn(SETTINGS, name));
  if (unknown !== undefined) throw new Error(`Unknown preset setting ${unknown} in ${folder}`);
  const missing = Object.keys(SETTINGS).find((name) => !settings.has(name));
  if (missing !== undefined) throw new Error(`Missing preset setting ${missing} in ${folder}`);
  const invalid = [...settings].find(([name, text]) => {
    const rule = SETTINGS[name];

    return rule instanceof Set ? !rule.has(text) : !rule.test(text);
  });
  if (invalid) throw new Error(`Invalid preset setting ${invalid.join("=")} in ${folder}`);
}
