"""Prettier cannot parse QML's JavaScript libraries (they start with ".pragma library"): .prettierignore must list
each one, and tests/tools_prettier_pragma.py checks their layout instead (make format-check)."""

import json
import subprocess

import pytest
from conftest import CHECKOUT as REPO

IGNORED = set((REPO / ".prettierignore").read_text().splitlines())
SKIPPED_FOLDERS = ("node_modules", ".git", "test-output", "report")


def pragma_libraries():
    return sorted(
        str(path.relative_to(REPO))
        for path in REPO.rglob("*.js")
        if not set(path.relative_to(REPO).parts) & set(SKIPPED_FOLDERS)
        and path.read_text(errors="replace").startswith(".pragma")
    )


@pytest.mark.parametrize("library", pragma_libraries())
def test_prettier_leaves_each_qml_javascript_library_alone(library):
    assert library in IGNORED


@pytest.mark.skipif(not (REPO / "node_modules/eslint").exists(), reason="eslint is not installed (make node_modules)")
def test_eslint_skips_every_qml_javascript_library_and_the_build_folder():
    skipped = [*pragma_libraries(), "build/aero-native/effects/main.js"]
    asked = (
        'import { ESLint } from "eslint";'
        "const eslint = new ESLint();"
        "const paths = JSON.parse(process.argv[1]);"
        "const ignored = await Promise.all(paths.map((path) => eslint.isPathIgnored(path)));"
        "console.log(JSON.stringify(paths.filter((_, index) => !ignored[index])));"
    )
    linted = subprocess.run(
        ["node", "--input-type=module", "-e", asked, json.dumps(skipped)],
        cwd=REPO,
        capture_output=True,
        text=True,
        check=True,
    ).stdout

    assert json.loads(linted) == []
