"""Where the Windows 7 bitmaps the Aero comparisons need are looked for."""

from pathlib import Path

import aero_sprites


def test_aero_bitmaps_are_read_from_src_aero_msstyles_in_the_home_unless_a_folder_is_named(monkeypatch):
    monkeypatch.delenv("AERO_MSSTYLES_DIR", raising=False)
    unnamed = aero_sprites.sprite_dir()
    monkeypatch.setenv("AERO_MSSTYLES_DIR", "/elsewhere")
    assert (unnamed, aero_sprites.sprite_dir()) == (Path.home() / "src/aero-msstyles", Path("/elsewhere"))
