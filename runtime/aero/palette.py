"""Aero glass frame colours as plain data, no Qt.

Measured from the Windows 7 aero.msstyles DWM atlas (tests/aero/aero_sprites.py serves it; the bitmaps are not in
the repository). DWMWindow's LEFTFRAME is an 11-pixel row per state, active first: the window's outer dark line, a
white highlight inside it, the transparent glass band DWM tints and blurs, then a light and a dark line against the
client area. Each line is (colour, alpha) per state; sample_column is the LEFTFRAME column it was read from
(tests/aero/test_aero_palette.py). The widths are the screenshots': DWM draws each line one pixel wide.
"""

FRAME_LINES = {
    "outer": {"active": ("#000000", 204), "inactive": ("#000000", 153), "width": 1, "sample_column": 0},
    "highlight": {"active": ("#FFFFFF", 204), "inactive": ("#FEFEFE", 153), "width": 1, "sample_column": 2},
    "client_light": {"active": ("#FEFEFE", 145), "inactive": ("#FEFEFE", 145), "width": 1, "sample_column": 8},
    "client_dark": {"active": ("#181818", 146), "inactive": ("#181818", 146), "width": 1, "sample_column": 9},
}

# The frame's glass: a fill KWin's blur shows the window's surroundings through. Windows 7 mixes its colorization
# colour (Sky, #74B8FC), the blurred background and an afterglow; the frame has no streaks, so it matches their
# average: the median glass along win7dragedge.png's (active, #528BB9) and win7screenres.png's (inactive, #5DABE8)
# right borders over the plain #4395D1 desktop. One background cannot separate opacity from colour, so opacity keeps
# Windows 7's default 49% share for the background (inactive: the least that keeps the colour in range, which lands
# on Sky itself) and the colour is solved to give the median.
REFERENCE_DESKTOP = "#4395D1"
GLASS = {"active": ("#6081A2", 130), "inactive": ("#77C1FF", 128)}
# The restored frame's glass where a plain fill stands in for DWM, solved from two VM backdrops: black, which
# shows (10,15,20) active and (4,7,9) inactive in the widget gallery, and the caption recordings' desktop.
FRAME_GLASS = {"active": ("#3D5B79", 42), "inactive": ("#66B2E6", 10)}
# The warm white light DWM lays on that glass, measured on the widget gallery's right side, which the screen-wide
# streaks leave clear. The glow of each upper corner fades along x + lean y, in pixels from the corner, steeper in the
# caption's rows than down the side border; the reflection on the side borders brightens down to a quarter of the
# height between the caption and the bottom border and fades out over the next two rows. An inactive window's
# reflection keeps the given share.
LIGHT = "#FFFAF5"
CORNER_GLOW_SIZE = 224
CORNER_GLOW_LEAN = {"caption": 1.85, "side": 1.19}
CORNER_GLOW = {
    "active": (
        (0, 0.4),
        (60, 0.392),
        (80, 0.38),
        (98, 0.348),
        (108, 0.32),
        (116, 0.296),
        (124, 0.266),
        (132, 0.238),
        (140, 0.21),
        (148, 0.177),
        (156, 0.144),
        (164, 0.11),
        (172, 0.084),
        (180, 0.059),
        (188, 0.039),
        (196, 0.027),
        (204, 0.016),
        (212, 0.008),
        (222, 0),
    ),
    "inactive": (
        (0, 0.232),
        (60, 0.228),
        (80, 0.216),
        (98, 0.192),
        (108, 0.172),
        (116, 0.156),
        (124, 0.137),
        (132, 0.121),
        (140, 0.105),
        (148, 0.088),
        (156, 0.072),
        (164, 0.055),
        (172, 0.04),
        (180, 0.028),
        (188, 0.018),
        (196, 0.011),
        (204, 0.006),
        (214, 0),
    ),
}
SIDE_REFLECTION_SHARE = 0.2475
SIDE_REFLECTION = (
    (0, 0),
    (0.44, 0),
    (0.53, 0.04),
    (0.64, 0.135),
    (0.7, 0.225),
    (0.76, 0.32),
    (0.866, 0.6),
    (0.984, 0.77),
    (1, 0),
)
INACTIVE_REFLECTION = 0.15
# The same light over the glass effect, which draws the streaks itself. In the caption it is DWMWindow's
# LEFTHIGHLIGHTCORNER, at its 75% opacity and half as strong on an inactive window; the side borders are measured on
# the widget gallery with the effect's own glass taken away.
NATIVE_LIGHT = "#FFFFFF"
NATIVE_CORNER_GLOW = {
    "caption": (
        1.71,
        (
            (0, 0.382),
            (40, 0.372),
            (60, 0.362),
            (80, 0.35),
            (98, 0.334),
            (108, 0.318),
            (116, 0.302),
            (124, 0.281),
            (132, 0.256),
            (140, 0.226),
            (148, 0.192),
            (156, 0.156),
            (164, 0.122),
            (172, 0.091),
            (180, 0.065),
            (188, 0.046),
            (196, 0.031),
            (204, 0.02),
            (212, 0.012),
            (222, 0),
        ),
    ),
    "side": (
        0.96,
        (
            (0, 0.387),
            (40, 0.363),
            (60, 0.346),
            (80, 0.317),
            (98, 0.264),
            (108, 0.217),
            (116, 0.171),
            (124, 0.13),
            (132, 0.09),
            (140, 0.058),
            (148, 0.036),
            (156, 0.024),
            (164, 0.017),
            (172, 0.008),
            (180, 0.003),
            (188, 0),
        ),
    ),
}
NATIVE_INACTIVE_GLOW = 0.5
NATIVE_SIDE_REFLECTION = {
    "active": (
        (0, 0),
        (0.4, 0),
        (0.5, 0.07),
        (0.56, 0.125),
        (0.614, 0.17),
        (0.669, 0.205),
        (0.724, 0.27),
        (0.778, 0.41),
        (0.834, 0.54),
        (0.888, 0.63),
        (0.943, 0.71),
        (0.984, 0.77),
        (1, 0),
    ),
    "inactive": (
        (0, 0),
        (0.36, 0),
        (0.456, 0.025),
        (0.56, 0.04),
        (0.7, 0.05),
        (0.778, 0.062),
        (0.834, 0.08),
        (0.888, 0.094),
        (0.984, 0.104),
        (1, 0),
    ),
}
# Maximized Notepad's caption is darker than the restored window over the
# same Sky desktop. Leave the background visible through its stronger tint.
# Row 19 below Restore in the 96-DPI motion recording is #62809F over the equivalent #6E93BA desktop.
MAXIMIZED_GLASS = {"active": ("#5D7894", 182), "inactive": GLASS["inactive"]}

# Geometry measured on win7dragedge.png (active Notepad) and win7screenres.png (inactive window), in pixels at 96 DPI.
BORDER = 8  # sides and bottom: outer, highlight, 4 glass, client light, client dark
TITLE_HEIGHT = 30  # outer, highlight, 26 glass, client light, client dark
TOP_RADIUS, BOTTOM_RADIUS = 7.75, 7.75
# The caption buttons, right to left from 6 pixels inside the outer edge, directly under the outer line. DWM draws
# each atlas cell without its duplicated outer ring and the cells abut: Notepad's light outline is column 412, the
# dark seams that start Maximize and Close are 441 and 468, the last light column is 516, on rows 220..239.
BUTTON_HEIGHT = 20
BUTTON_WIDTHS = {"minimize": 29, "maximize": 27, "close": 49}
# The 144-DPI guest's 45, 40.5 and 75 device pixels as the 96-DPI units of the optical masters.
LARGE_BUTTON_WIDTHS = {"minimize": 30, "maximize": 27, "close": 50}
BUTTON_RIGHT_INSET = 6
# DWM lays a glow over a hovered caption button (BUTTONGLOW, BUTTONCLOSEGLOW): a ring whose hollow leaves the face
# clear. The settled hover less the resting frame of the 96-DPI recordings gives the part inside the cell. The hollow
# starts one column in, ends hollow_right columns before the cell's right edge and reaches down to row 18.64 between
# 3-pixel corners; the ring's opacity rises from `ends` at the cell's sides to `peak`, `reach` pixels in.
GLOW_HOLLOW = {"left": 1, "bottom": 18.64, "radius": 3}
CAPTION_GLOW = {"colour": "#60D2FF", "ends": 0.57, "peak": 0.92, "reach": 9, "hollow_right": 0}
CLOSE_GLOW = {"colour": "#FF805E", "ends": 0.41, "peak": 0.73, "reach": 11, "hollow_right": 1}
# Where a caption button's glyph is centred: its face's content margins (left, right, top, bottom) in the atlas.
BUTTON_CONTENT = {"caption-end": (3, 1, 2, 4), "caption": (2, 3, 2, 4), "close": (1, 2, 2, 4)}

# The superbar, 40 rows: a dark line and a highlight along its top (the composited TaskBand2 BARTOP part and the
# screenshots agree), then glass. TASKBAR_GLASS is win7dragedge.png's rows 730..767 under DWM's streaks (each
# row's median over the empty columns of the glass solved through them, tests/aero/aero_model.bar_under_streaks),
# over the plain #4395D1 desktop; the
# generator solves each row's fill at the frame glass' opacity so it shows the same there.
TASKBAR_HEIGHT = 40
TASKBAR_EDGE = (("#000000", 153), ("#FFFFFF", 102))
TASKBAR_GLASS = ["#4582B4"] * 38

# Windows 7 darkens the bar behind the orb: black over the glass at opacity, below the bar's top line and highlight
# (rows START_SHADE_TOP..39), within an ellipse anchored at the bar's bottom-left corner whose height is height_scale
# of its width: flat out to flat pixels, fading out by reach, sooner in the upper rows than at the foot. Fitted to
# win7screenres.png outside the orb and the first pinned icon, within four levels, the same in every reference.
START_SHADE = {"opacity": 64, "flat": 56, "reach": 94, "height_scale": 0.55}
START_SHADE_TOP = 2

# TaskBar::Rebar GRIPPER (aero.msstyles IMAGE_1054, 12 by 12, sizing margins 2, 2, 4, 4): a 2 by 2 dot every 3 columns
# from x 2 and every 4 rows from y 5, tiled down the grip. The dot's pixels, row by row: (colour, alpha).
GRIP_DOT = [[("#FFFFFF", 72), ("#000000", 108)], [("#000000", 108), ("#000000", 180)]]
GRIP_COLUMNS = (2, 5, 8)
GRIP_FIRST_ROW, GRIP_ROW_PITCH, GRIP_MARGIN = 5, 4, 4
GRIP_WIDTH = 12
