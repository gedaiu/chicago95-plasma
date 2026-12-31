import ast
import re
import sys

from conftest import CHECKOUT as REPO

PACKAGE_OF_MODULE = {"PIL": "pillow", "xdg": "pyxdg", "dbus": "dbus-python", "fontTools": "fonttools"}


def packages_ci_installs():
    workflow = (REPO / ".github/workflows/tests.yml").read_text()
    install = re.search(r"run: (pip install .* -r requirements-dev\.txt)\n\s+- name: Windows 7", workflow).group(1)
    listed = install.split()[2:-2] + (REPO / "requirements-dev.txt").read_text().split()
    return {re.split(r"[=<>]", package)[0].lower() for package in listed}


def modules_imported_while_collecting(test_module):
    statements = ast.parse(test_module.read_text()).body
    plain = [alias.name for node in statements if isinstance(node, ast.Import) for alias in node.names]
    absolute = [node.module for node in statements if isinstance(node, ast.ImportFrom) and node.level == 0]
    return {name.split(".")[0] for name in plain + absolute}


def test_every_package_a_test_module_imports_while_collecting_is_one_ci_installs():
    ours = {path.stem for path in REPO.rglob("*.py") if "node_modules" not in path.parts}
    ours |= {module.parent.name for folder in ("tests", "runtime") for module in (REPO / folder).rglob("*.py")}
    missing = {
        f"{test_module.relative_to(REPO)}: {module}"
        for test_module in (REPO / "tests").rglob("test_*.py")
        for module in modules_imported_while_collecting(test_module) - set(sys.stdlib_module_names) - ours
        if PACKAGE_OF_MODULE.get(module, module).lower() not in packages_ci_installs()
    }

    assert missing == set()
