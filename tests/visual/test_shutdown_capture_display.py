import parity
import pytest
from PIL import Image

LIGHT = (223, 223, 223)
FACE = (192, 192, 192)


@pytest.mark.parametrize(
    ("theme", "source", "shown"),
    [("win95", "shutdown-96dpi.png", FACE), ("win98", "shutdown.png", FACE), ("win7", "shutdown.png", LIGHT)],
)
def test_shutdown_render_shows_dfdfdf_as_c0c0c0_only_for_the_16_colour_9x_captures(
    theme, source, shown, tmp_path, monkeypatch
):
    def render_light(_folder, _component, output, size, **_options):
        Image.new("RGB", size, LIGHT).save(output)

    monkeypatch.setattr(parity, "render_properties", render_light)
    expected, actual = parity.shutdown_chooser_images(theme, tmp_path, source, 1)
    assert actual == Image.new("RGB", expected.size, shown)


@pytest.mark.parametrize(("theme", "source"), [("win95", "shutdown-96dpi.png"), ("win98", "shutdown.png")])
def test_9x_shutdown_capture_at_96_dpi_holds_at_most_16_colours_without_dfdfdf(theme, source):
    with Image.open(parity.THEMES[theme][0] / source) as reference:
        colours = {colour for _, colour in reference.convert("RGB").getcolors(reference.width * reference.height)}
    assert len(colours) <= 16 and LIGHT not in colours
