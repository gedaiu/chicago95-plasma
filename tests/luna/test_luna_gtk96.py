"""The Luna GTK theme's 96 DPI rules (lib/chicago95lunagtk96.py), whose looks tests/visual/parity.py compares."""

import re
import sys
from base64 import b64decode

import pytest
from conftest import REPO

sys.path[:0] = [str(REPO / "luna/lib"), str(REPO / "lib")]
import chicago95lunagtk96 as gtk96  # noqa: E402


def covered(length):
    """The rows of a thumb the grip's cover hides, resolved as GTK resolves its background position."""
    offset = (length - gtk96.GRIP_COVER_LENGTH) * gtk96.GRIP_COVER_SLOPE + gtk96.GRIP_COVER_OFFSET
    return set(range(offset, offset + gtk96.GRIP_COVER_LENGTH)) & set(range(length))


@pytest.mark.parametrize("length", range(8, 17))
def test_a_thumb_under_17_pixels_hides_its_whole_grip_as_xp_leaves_it_out(length):
    grip_top = (length - 8) // 2
    assert set(range(grip_top, grip_top + 8)) - covered(length) == set()


@pytest.mark.parametrize("length", (17, 18, 40, 400))
def test_a_thumb_from_17_pixels_on_shows_its_grip(length):
    assert covered(length) == set()


@pytest.mark.parametrize("axis", ("horizontal", "vertical"))
def test_a_disabled_scrollbar_has_no_thumb_to_cover(axis):
    assert "background-image" not in gtk96.scroll_thumb_css(f"scrollbar.{axis}", axis, ":disabled", "disabled", 17)


@pytest.mark.parametrize("gtk3", [True, False])
def test_no_part_of_an_upright_progress_trough_is_drawn_wider_than_the_12_pixels_it_fills(gtk3):
    trough = gtk96.progress_css(gtk3).split("progressbar.vertical > trough {")[1].split("}")[0]
    drawings = [b64decode(data).decode() for data in re.findall(r"svg\+xml;base64,([^\"]+)", trough)]
    assert max(int(re.search(r'width="(\d+)"', drawing)[1]) for drawing in drawings) <= 12


def test_the_grip_cover_is_drawn_at_its_full_length_so_gtk_3_never_fades_its_stretched_ends():
    image, _, size = gtk96.grip_cover(False, "")
    drawing = b64decode(re.search(r"base64,([^\"]+)", image)[1]).decode()
    assert (re.search(r'width="(\d+)" height="(\d+)"', drawing).groups(), size) == (("8", "120"), "8px 120px")


@pytest.mark.parametrize(("horizontal", "start"), [(True, "M5 "), (False, "M4 ")])
def test_a_level_thumbs_grip_stands_a_row_lower_than_an_upright_ones(horizontal, start):
    drawn = gtk96.tiles.scroll_thumb_svg(horizontal, 20, "normal")
    grip = drawn.split('stroke="#EEF4FE"')[0].rsplit('d="', 1)[1]
    assert grip.startswith(start)


def test_a_hot_header_wears_the_theme_bitmaps_orange_rows_and_a_pressed_one_its_dark_line():
    css = gtk96.header_states("button")
    hot, pressed = css.split("button:active")
    assert (all(row.lower() in hot.lower() for row in ("#FAAB00", "#FCC247", "#FAB218")), "#A5A597" in pressed) == (
        True,
        True,
    )


@pytest.mark.parametrize(("axis", "padding"), [("horizontal", "0 5px 0 6px"), ("vertical", "5px 0 6px")])
def test_a_gtk_3_track_with_or_without_marks_stops_its_thumb_at_the_grooves_ends(axis, padding):
    css = gtk96.slider_css(gtk3=True)
    insets = [rule for rule in css.split("}") if f"scale.{axis} trough {{" in rule and f"padding: {padding};" in rule]
    assert len(insets) == 1


def test_a_track_with_marks_above_it_turns_its_thumb_round_the_grooves_middle():
    css = gtk96.slider_css(gtk3=False)
    above = css.split("scale.horizontal.marks-before:not(.marks-after) > trough > slider {")[1].split("}")[0]
    below = css.split("scale.horizontal > trough > slider {")[1].split("}")[0]
    assert ("margin: -9px 0 -8px;" in above, "margin: -8px 0 -9px;" in below) == (True, True)


def test_a_resting_tab_ends_one_pixel_before_the_next_tab_as_xp_leaves_a_gap_between_them():
    resting = gtk96.notebook_css().split("tabs > tab {")[1].split("}")[0]
    assert (gtk96.far("x", 1) in resting, gtk96.far("x", 0) in resting) == (True, False)


@pytest.mark.parametrize("gtk3", [True, False])
def test_menu_bar_of_19_rows_ends_in_a_white_line(gtk3):
    menu_bar = gtk96.bar_css(gtk3).partition("menubar {")[2].partition("}")[0]

    assert ("min-height: 19px" in menu_bar, "border-bottom: 1px solid #FFFFFF" in menu_bar) == (True, True)


@pytest.mark.parametrize("gtk3", [True, False])
def test_every_drawing_picked_above_100_percent_holds_two_pixels_for_each_one_it_covers(gtk3, tmp_path):
    sheet = gtk96.luna_gtk96_controls_css(tmp_path, gtk3=gtk3)
    if gtk3:
        names = re.findall(r', url\("file://[^"]+/([^"/]+\.svg)"\)\)', sheet)
        drawings = [(tmp_path / name).read_text() for name in names]
    else:
        drawings = [
            b64decode(data).decode() for data in re.findall(r', url\("data:[^"]+xml;base64,([^"]+)"\)\)', sheet)
        ]
    named = r'width="([\d.]+)" height="([\d.]+)" viewBox="\S+ \S+ (\S+) (\S+)"'
    sizes = [re.search(named, art) for art in drawings]
    densities = {(float(size[1]) / float(size[3]), float(size[2]) / float(size[4])) for size in sizes}

    assert (len(drawings) > 100, densities) == (True, {(2.0, 2.0)})
