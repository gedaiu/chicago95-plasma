"""The gallery fixture shows the application icon Windows drew in the reference caption."""

from gallery.window_icon import LUNA_ORIGIN, native_window_icon
from PIL import Image

ACTIVE, INACTIVE = (0, 0, 128), (128, 128, 128)
RED, HALF_BLACK = (255, 0, 0, 255), (0, 0, 0, 128)


def captured(title, icon, origin):
    capture = Image.new("RGBA", (40, 40), title)
    capture.alpha_composite(icon, origin)
    return capture.convert("RGB")


def test_the_icon_shared_by_active_and_inactive_120_dpi_captions_is_recovered_with_its_transparency():
    icon = Image.new("RGBA", (20, 20), (0, 0, 0, 0))
    icon.putpixel((3, 4), RED)
    icon.putpixel((4, 4), ACTIVE + (255,))
    icon.putpixel((5, 4), HALF_BLACK)
    recovered = native_window_icon(captured(ACTIVE, icon, (6, 5)), captured(INACTIVE, icon, (6, 5)), 1.25)
    assert (recovered.size, [recovered.getpixel((x, 4)) for x in (2, 3, 4, 5)]) == (
        (20, 20),
        [(0, 0, 0, 0), RED, ACTIVE + (255,), HALF_BLACK],
    )


def test_the_96_dpi_icon_is_16_pixels_at_the_same_origin():
    icon = Image.new("RGBA", (16, 16), RED)
    recovered = native_window_icon(captured(ACTIVE, icon, (6, 5)), captured(INACTIVE, icon, (6, 5)), 1)
    assert (recovered.size, recovered.getcolors()) == ((16, 16), [(256, RED)])


def test_a_pixel_windows_xored_onto_both_titles_is_the_faint_pixel_closest_to_both_captures():
    active, inactive = Image.new("RGB", (40, 40), ACTIVE), Image.new("RGB", (40, 40), INACTIVE)
    active.putpixel((6, 5), (9, 0, 128))
    inactive.putpixel((6, 5), (137, 128, 128))
    assert native_window_icon(active, inactive, 1.25).getpixel((0, 0)) == (255, 51, 128, 10)


def test_a_half_transparent_pixel_over_gradient_titles_is_recovered_from_the_title_colour_of_its_own_column():
    active, inactive = Image.new("RGBA", (40, 40), ACTIVE), Image.new("RGBA", (40, 40), INACTIVE)
    for x in range(40):
        for y in range(40):
            active.putpixel((x, y), (0, 0, 128 + 3 * x, 255))
            inactive.putpixel((x, y), (128 + 3 * x, 128 + 3 * x, 128 + 3 * x, 255))
    icon = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    icon.putpixel((15, 15), HALF_BLACK)
    active.alpha_composite(icon, (6, 5))
    inactive.alpha_composite(icon, (6, 5))
    recovered = native_window_icon(active.convert("RGB"), inactive.convert("RGB"), 1)
    assert recovered.getpixel((15, 15)) == HALF_BLACK


def test_a_clear_pixel_is_recovered_from_a_known_title_whose_neighbours_have_other_colours():
    titles = [Image.new("RGB", (40, 40), colour) for colour in (ACTIVE, INACTIVE)]
    for title, colour in zip(titles, ("black", "white"), strict=True):
        title.paste(colour, (9, 12, 10, 13))
    assert native_window_icon(*titles, 1, LUNA_ORIGIN, titles).getpixel((3, 4)) == (0, 0, 0, 0)
