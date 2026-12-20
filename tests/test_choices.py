import chicago95animations
import chicago95setup
import pytest
from conftest import REPO
from test_install import dry_run_log

CHOICE_SETTINGS = """
    DECORATION WIDGET_STYLE TASKBAR_STYLE CONTROL_PANEL_STYLE START_MENU_STYLE ICONS
    START_LOGO LOGIN_LOGO LOGIN_ICON COMPANY_LOGO LOGIN_STYLE BOOT_STYLE BACKGROUND_FILL
    BACKGROUND_MODE DESKTOP_ICONS QUICK_LAUNCH TASK_GROUPING BEVEL
""".split()


def test_decoration_lists_classic_windows_xp_and_windows_7_in_display_order():
    assert chicago95setup.setting_choices("DECORATION") == [
        ("Classic", "classic"),
        ("Windows XP", "luna"),
        ("Windows 7", "aero"),
    ]


def test_unknown_setting_raises_key_error_for_unknown():
    with pytest.raises(KeyError) as error:
        chicago95setup.setting_choices("UNKNOWN")
    assert error.value.args == ("UNKNOWN",)


@pytest.mark.parametrize("look", sorted((REPO / "looks").glob("*.conf")), ids=lambda path: path.stem)
def test_shipped_look_has_no_values_outside_its_choice_lists(look):
    settings = chicago95setup.read_key_values(look)
    allowed = {key: {value for _, value in chicago95setup.setting_choices(key)} for key in CHOICE_SETTINGS}
    animations = chicago95animations.read_animations(REPO / "setup/animations.conf")
    for key in ("ANIM_MINIMIZE", "ANIM_MAXIMIZE"):
        allowed[key] = {choice.value for choice in animations.choices[key]}
    assert {key: settings[key] for key, values in allowed.items() if settings[key] not in values} == {}


def test_control_panel_installs_choices_json_beside_its_libraries(tmp_path):
    assert ".local/lib/chicago95/choices.json" in dry_run_log(tmp_path, "--components=controlpanel")
