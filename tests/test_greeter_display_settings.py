import os
import subprocess
from pathlib import Path

import pytest

SETUP = Path(__file__).resolve().parents[1] / "setup"


@pytest.mark.parametrize("original", [None, "previous"])
def test_login_profile_can_be_reapplied_and_restored(tmp_path, original):
    profile = tmp_path / ".config/kwinoutputconfig.json"
    profile.parent.mkdir()
    if original:
        profile.write_text(original)
    for mode, value in [("install", "4K"), ("install", "rotated"), ("restore", original)]:
        subprocess.run(
            ["sh", SETUP / "sddm-output.sh", mode],
            env={**os.environ, "HOME": str(tmp_path)},
            input=value or "",
            text=True,
            check=True,
        )
        assert (profile.read_text() if profile.exists() else None) == value


@pytest.mark.parametrize("original", [None, "2"])
def test_native_canvas_preserves_the_explicit_plymouth_scale(tmp_path, original):
    config = tmp_path / "plymouthd.conf"
    config.write_text("[Daemon]\nTheme=Chicago95-2000\n" + (f"DeviceScale={original}\n" if original else ""))
    for mode, expected in [("enable", original or "1"), ("enable", original or "1"), ("restore", original)]:
        subprocess.run(["sh", SETUP / "plymouth-native-scale.sh", mode, config], check=True)
        lines = config.read_text().splitlines()
        assert "Theme=Chicago95-2000" in lines
        assert [line for line in lines if line.startswith("DeviceScale=")] == (
            [f"DeviceScale={expected}"] if expected else []
        )
