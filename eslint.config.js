// re:cinq house rules for the JS here; its stylistic rules add the blank lines prettier never inserts.
import stylistic from "@stylistic/eslint-plugin";
import reLint from "@re-cinq/eslint-plugin-re-lint";
import tseslint from "typescript-eslint";
import { execFileSync } from "node:child_process";
import { existsSync, readFileSync } from "node:fs";
import { join } from "node:path";

const repo = import.meta.dirname;
const trackedScripts = execFileSync("git", ["ls-files", "-co", "--exclude-standard", "*.js"], {
  cwd: repo,
  encoding: "utf8",
}).split("\n");
// QML JavaScript libraries begin with ".pragma library", which no JavaScript parser accepts.
const qmlJavaScriptLibraries = trackedScripts.filter(
  (script) =>
    script && existsSync(join(repo, script)) && readFileSync(join(repo, script), "utf8").startsWith(".pragma"),
);

const houseRules = reLint.configs.recommended({ tseslint, stylistic });
const scopedToJavaScript = (config) => (config.files ? config : { ...config, files: ["**/*.js"] });

export default tseslint.config(
  {
    ignores: [
      "node_modules/**",
      "runtime/data/clippy/**",
      "tests/references/**",
      "docs/**",
      "test-output/**",
      "report/**",
      "build/**",
      "runtime/build/**",
      ...qmlJavaScriptLibraries,
      // user.js is a list of Firefox preferences, so its boolean arguments are data, not behaviour flags.
      "runtime/config/firefox-user.js",
    ],
  },
  { files: ["**/*.js"], languageOptions: { ecmaVersion: 2022, sourceType: "script" } },
  ...houseRules.map(scopedToJavaScript),
);
