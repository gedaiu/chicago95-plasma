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


def test_win7_shutdown_render_holds_ok_at_the_750_ms_pulse_face_ecf5fa_of_the_capture(tmp_path):
    folder = parity.THEMES["win7"][0]
    with Image.open(folder / "shutdown.png") as reference:
        native = reference.convert("RGB")
    output = tmp_path / "shutdown.png"
    parity.render_properties(folder, "shutdown", output, native.size)
    with Image.open(output) as rendered:
        assert (native.getpixel((220, 190)), rendered.convert("RGB").getpixel((220, 190))) == ((236, 245, 250),) * 2
