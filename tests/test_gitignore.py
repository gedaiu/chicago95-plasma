import subprocess

from conftest import CHECKOUT


def test_runtime_sources_under_bin_config_and_data_are_not_ignored():
    sources = [
        "runtime/bin/chicago95-control-panel",
        "runtime/config/gtk/css/gtk3.css",
        "runtime/data/plasmashell-menus.qss",
        "runtime/plasmoids/org.chicago95.tasks/contents/config/main.xml",
    ]
    ignored = subprocess.run(
        ["git", "check-ignore", *sources], cwd=CHECKOUT, capture_output=True, text=True, check=False
    )
    assert ignored.stdout.splitlines() == []
