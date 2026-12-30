"""Windows 7's own caption buttons, as the theme stores them for 100% scale."""

import importlib.util
import io
import re
import shutil
import subprocess

import numpy as np
import pytest
from conftest import REPO
from PIL import Image
from reference import qimage_to_pil

ORIGINALS = REPO / "aero/aurorae/theme/originals"
MOTION = REPO.parent / "tests/references/themes/win7/motion"
WIDTHS = {"minimize": 29, "maximize": 27, "restore": 27, "close": 49}
# The first cell column in each recording, and the recording's frame with the settled glow.
RECORDED_FROM = {"minimize": 1, "maximize": 1, "close": 0}
SETTLED_HOVER = 55
# How far the glow reaches past the left and the top of its button.
GLOW_LEFT, GLOW_TOP = 10, 9


def premultiplied(image):
    pixels = np.asarray(image.convert("RGBA")).astype(float)
    alpha = pixels[..., 3:] / 255
    return np.dstack([pixels[..., :3] * alpha, alpha])


def original(name):
    with Image.open(ORIGINALS / f"{name}.png") as image:
        return premultiplied(image)


def over(top, bottom):
    return top[..., :3] + bottom * (1 - top[..., 3:])


def recorded(kind, frame):
    with Image.open(MOTION / f"caption-{kind}.png") as sheet:
        width = sheet.width // 10
        x, y = frame % 10 * width, frame // 10 * 25
        tile = np.asarray(sheet.convert("RGB").crop((x, y + 2, x + width, y + 22))).astype(float)
    return tile[:, : WIDTHS[kind] - RECORDED_FROM[kind]]


def glass_behind(face, kind):
    """The glass a resting button stood on, from the pixels that let it through."""
    clear = 1 - face[..., 3:]
    glass = np.where(clear > 0.25, (recorded(kind, 0) - face[..., :3]) / np.maximum(clear, 1e-9), np.nan)
    return np.nanmedian(glass, axis=(0, 1))


def own_columns(pixels, kind):
    return pixels[:, RECORDED_FROM[kind] : WIDTHS[kind]]


@pytest.mark.parametrize("kind", WIDTHS)
def test_every_state_fills_its_cell(kind):
    sizes = {path.stem: Image.open(path).size for path in ORIGINALS.glob(f"{kind}-*.png")}
    glow = sizes.pop(f"{kind}-glow")
    assert sizes == {
        f"{kind}-{state}": (WIDTHS[kind], 20)
        for state in (
            "active",
            "inactive",
            *(f"{look}{window}" for look in ("hover", "pressed", "deactivated") for window in ("", "-inactive")),
        )
    }
    assert glow == (WIDTHS[kind] + (19 if kind == "close" else 20), 37)


@pytest.mark.parametrize("kind", RECORDED_FROM)
def test_resting_button_over_flat_glass_is_the_recorded_one(kind):
    face = own_columns(original(f"{kind}-active"), kind)
    error = np.abs(over(face, glass_behind(face, kind)) - recorded(kind, 0)).max(axis=2)
    # The recorded glass is lighter at the top than below, which shows through Minimize the most.
    assert np.median(error) < 2.5
    assert np.percentile(error, 95) < 7


@pytest.mark.parametrize("kind", RECORDED_FROM)
def test_glow_over_the_hot_button_is_the_recorded_hover(kind):
    glass = glass_behind(own_columns(original(f"{kind}-active"), kind), kind)
    glow = original(f"{kind}-glow")[GLOW_TOP : GLOW_TOP + 20, GLOW_LEFT : GLOW_LEFT + WIDTHS[kind]]
    face = over(own_columns(original(f"{kind}-hover"), kind), glass)
    error = np.abs(over(own_columns(glow, kind), face) - recorded(kind, SETTLED_HOVER)).max(axis=2)
    assert np.median(error) < 1
    assert np.percentile(error, 95) < 3


def test_sources_name_the_importer_of_the_caption_buttons():
    sources = (REPO.parent / "tests/references/SOURCES.md").read_text()
    assert re.search(r"import-windows-7-icons\.py captions", sources)


GLASS = np.array([82, 140, 185])


def caption_view(kind, scale, *, active=True, hovered=False):
    from PySide6.QtCore import QUrl
    from PySide6.QtGui import QColor
    from PySide6.QtQuick import QQuickView
    from PySide6.QtTest import QTest

    folder = REPO / "aero/aurorae"
    view = QQuickView()
    view.setColor(QColor(*GLASS))
    view.setInitialProperties(
        {
            "artwork": str(folder / f"theme/{kind}.svg"),
            "activeWindow": active,
            "hovered": hovered,
            "held": False,
            "closeButton": kind == "close",
            "outputScale": scale,
            "width": WIDTHS.get(kind, 27),
            "height": 20,
        }
    )
    view.setSource(QUrl.fromLocalFile(str(folder / "caption/contents/ui/CaptionFace.qml")))
    assert view.status() == QQuickView.Ready, [error.toString() for error in view.errors()]
    view.show()
    QTest.qWait(50)
    return view


def grabbed(view):
    return np.asarray(qimage_to_pil(view.grabWindow()).convert("RGB")).astype(int)


def test_kwin_draws_other_scales_and_other_buttons_without_the_originals(qt_app):
    for kind, scale in (("close", 1.25), ("close", 1.5), ("help", 1)):
        view = caption_view(kind, scale)
        assert view.rootObject().property("originals") == ""
        view.close()


@pytest.mark.parametrize("kind", WIDTHS)
@pytest.mark.parametrize(("active", "state"), [(True, "active"), (False, "inactive")])
def test_kwin_shows_the_original_resting_button_at_100_percent(qt_app, kind, active, state):
    view = caption_view(kind, 1, active=active)
    drawn = grabbed(view)
    view.close()
    assert np.abs(drawn - over(original(f"{kind}-{state}"), GLASS)).max() <= 1.5


@pytest.mark.parametrize("kind", WIDTHS)
def test_kwin_lays_the_original_glow_over_the_hot_button_at_100_percent(qt_app, kind):
    view = caption_view(kind, 1, hovered=True)
    drawn = grabbed(view)
    view.close()
    glow = original(f"{kind}-glow")[GLOW_TOP : GLOW_TOP + 20, GLOW_LEFT : GLOW_LEFT + WIDTHS[kind]]
    assert np.abs(drawn - over(glow, over(original(f"{kind}-hover"), GLASS))).max() <= 2


@pytest.fixture(scope="module")
def gtk_caption():
    spec = importlib.util.spec_from_file_location("gtk_caption", REPO / "aero/gtk/caption.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def rasterized(path):
    drawn = subprocess.run(["rsvg-convert", str(path)], capture_output=True, check=True).stdout
    return premultiplied(Image.open(io.BytesIO(drawn)))


def test_gtk_draws_other_scales_without_the_originals(gtk_caption, tmp_path):
    gtk_caption.write_caption_faces(tmp_path / "96", gtk4=True, dpi=96)
    gtk_caption.write_caption_faces(tmp_path / "120", gtk4=True, dpi=120)
    drawings = [*(tmp_path / "96").glob("*@2x.svg"), *(tmp_path / "120").glob("*.svg")]
    assert drawings
    assert [path.name for path in drawings if "<image" in path.read_text()] == []


@pytest.mark.skipif(not shutil.which("rsvg-convert"), reason="needs rsvg-convert")
@pytest.mark.parametrize("kind", WIDTHS)
def test_gtk_faces_at_100_percent_are_the_originals_with_the_glow_over_the_hot_one(gtk_caption, tmp_path, kind):
    gtk_caption.write_caption_faces(tmp_path, gtk4=True, dpi=96)
    for state in ("active", "pressed", "deactivated-inactive"):
        drawn = over(rasterized(tmp_path / f"{kind}-{state}.svg"), GLASS)
        assert np.abs(drawn - over(original(f"{kind}-{state}"), GLASS)).max() <= 2
    full = original(f"{kind}-glow")[:, GLOW_LEFT : GLOW_LEFT + WIDTHS[kind]]
    lit = over(full[GLOW_TOP : GLOW_TOP + 20], over(original(f"{kind}-hover"), GLASS))
    assert np.abs(over(rasterized(tmp_path / f"{kind}-hover.svg"), GLASS) - lit).max() <= 2
    halo = rasterized(tmp_path / f"{kind}-glow.svg")
    assert halo.shape[:2] == (44, WIDTHS[kind])
    assert halo[12:32].max() == 0
    assert np.abs(over(halo[3:12], GLASS) - over(full[:9], GLASS)).max() <= 2
    assert np.abs(over(halo[32:40], GLASS) - over(full[29:], GLASS)).max() <= 2


def test_glow_covers_the_seam_and_edge_of_the_button_beside_it():
    with Image.open(MOTION / "caption-minimize.png") as sheet:
        width = sheet.width // 10
        x, y = SETTLED_HOVER % 10 * width, SETTLED_HOVER // 10 * 25
        lit = np.asarray(sheet.convert("RGB").crop((x + 28, y, x + 30, y + 25))).astype(float)
        resting = np.asarray(sheet.convert("RGB").crop((28, 0, 30, 25))).astype(float)
    beside = GLOW_LEFT + WIDTHS["minimize"]
    glow = original("minimize-glow")[GLOW_TOP - 2 : GLOW_TOP + 23, beside : beside + 2]
    assert np.abs(over(glow, resting) - lit).max() <= 2
