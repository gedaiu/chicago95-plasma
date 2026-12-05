import shutil

import login_theme
from PySide6.QtQuick import QQuickView


def test_the_classic_log_on_screen_loads_where_the_aero_page_and_the_plasma_modules_it_imports_are_missing(
    qt_app, tmp_path, monkeypatch
):
    theme = tmp_path / "source"
    shutil.copytree(login_theme.THEME, theme, ignore=shutil.ignore_patterns("AeroLogin.qml"))
    monkeypatch.setattr(login_theme, "THEME", theme)

    with login_theme.login_view(qt_app, tmp_path / "shown") as view:
        assert view.status() == QQuickView.Status.Ready
