"""The superbar's QML parts on the Chicago95Aero Plasma style, against Windows 7's taskbar."""

from conftest import REPO


def test_clock_date_format_spells_the_year_in_full_as_windows_7_does(qt_app):
    from js_library import call, load_js_library

    clock_format = load_js_library(REPO / "plasmoids/org.chicago95.clock/contents/ui/clockFormat.js")

    assert [call(clock_format, "fullYearDateFormat", short) for short in ("M/d/yy", "dd.MM.yyyy", "yy-MM-dd")] == [
        "M/d/yyyy",
        "dd.MM.yyyy",
        "yyyy-MM-dd",
    ]
