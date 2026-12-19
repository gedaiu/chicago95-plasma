"""Explorer's navigation band at 96 DPI, emitted into the installed GTK theme."""

from base64 import b64encode
from pathlib import Path

from gtk_header import rule

AERO = Path(__file__).resolve().parents[1] / "aero"


def svg_url(path):
    return f'url("data:image/svg+xml;base64,{b64encode(path.read_bytes()).decode()}")'


def navigation_css(*, gtk3):
    field = ".thunar toolbar .path-bar" if gtk3 else ".nautilus-window .nautilus-pathbar"
    toolbar = ".thunar toolbar" if gtk3 else ".nautilus-window .top-bar headerbar"
    shade = "linear-gradient(to bottom, transparent 22px, rgba(0, 0, 0, 0.06) 32px)"
    theme = Path.home() / ".themes/Chicago95Aero"
    recess = "../history-glass.svg" if gtk3 else (theme / "history-glass.svg").as_uri()
    # Explorer's band keeps its blue below the field, so nothing shades it.
    band = rule(
        toolbar,
        background_image=f'url("{recess}"), linear-gradient(to right, #7cbced 11px, #51a2e1 200px, #73b6eb)',
        background_position="left top, center",
        background_repeat="no-repeat",
    ) + rule(f"{toolbar}:dir(rtl)", background_position="right top, center")
    glass = rule(
        field,
        border_top_color="#3e505e",
        border_bottom_color="#7ea1bd",
        border_left_color="#586b79",
        border_right_color="#576b7a",
        border_radius="2px",
        background=(
            "linear-gradient(rgba(255, 255, 255, 0.70), rgba(255, 255, 255, 0.72) 20%, "
            "rgba(255, 255, 255, 0.72) 70%, rgba(255, 255, 255, 0.69))"
        ),
        box_shadow=(
            "0 -1px #8ec4f0, 0 1px #9fcdf1, -1px 0 #a6d0f0, 1px 0 #a2cef1, inset 0 1px #f4f9fe, "
            "inset 0 -1px #f0f7fd, inset 1px 0 #f4f9fe, inset -1px 0 #f4f9fe"
        ),
    ) + rule(f"{field} button:not(:disabled):not(:hover):not(:active) label", color="#434e54")
    if gtk3:
        # GtkToolbar allocates equal history cells. Two 33px cells and
        # Thunar's 5px location inset place the field at x=71.
        back = ".thunar toolbar > toolbutton:first-child button"
        forward = ".thunar toolbar > toolbutton:nth-child(2) button"
        return (
            band
            + glass
            + rule(forward, min_width="26px")
            + "".join(
                rule(f"{button} image", _gtk_icon_transform=f"translate(-{offset}px, 0.5px)")
                + rule(f"{button}:disabled", background_position=f"calc(50% - {offset}px) calc(50% + 0.5px)")
                for button, offset in ((back, 1), (forward, 6))
            )
        )

    # Files centres both widgets in a 42px caption row. The 12px lower
    # margin puts their common centre at 15px, as in Explorer's client.
    history = ".nautilus-window headerbar box.start > stack > widget > box > button.image-button"
    content = ".nautilus-window .content-pane headerbar > windowhandle > box"
    faces = "".join(
        rule(
            f"{history}:{child}-child:not(:disabled)",
            background_image=svg_url(AERO / "icons" / asset),
        )
        for child, asset in (("first", "go-previous.svg"), ("last", "go-next.svg"))
    )
    return (
        band
        + rule(".nautilus-window .sidebar-pane .top-bar headerbar", background=f"{shade}, #7cbced")
        + glass
        + rule(field, margin_bottom="12px")
        + rule(f"{content}:dir(ltr)", padding_left="3px")
        + rule(f"{content}:dir(rtl)", padding_right="3px")
        + rule(history, min_width="24px", min_height="24px", background_size="24px 24px", margin_bottom="12px")
        # Nautilus puts 6px between buttons. Explorer leaves 4px between
        # the two faces and 16px between Forward and the address border.
        + rule(f"{history}:last-child:dir(ltr)", margin_left="-2px", margin_right="10px")
        + rule(f"{history}:last-child:dir(rtl)", margin_right="-2px", margin_left="10px")
        + faces
    )
