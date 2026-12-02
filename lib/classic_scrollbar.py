"""Geometry shared by the Classic scrollbars at 120 DPI."""

SCROLLBAR_STEPPER_120 = 20
SCROLLBAR_CROSS_120 = 23
CHECKER_HIGHLIGHT_PIXELS = ((1, 0), (0, 1))


def checker_path():
    """Two square vector elements make the repeating device-pixel cell."""
    return "".join(f"M{x} {y}h1v1H{x}z" for x, y in CHECKER_HIGHLIGHT_PIXELS)


def arrow_points_120(direction):
    """The five-pixel deep stair-stepped arrow inside the native stepper."""
    horizontal = direction in ("left", "right")
    forward = direction in ("right", "down")
    offset = 8 if forward else 6 if horizontal else 7
    # Trace the two stairs of a triangle in major/cross-axis coordinates.
    points = [(0, 4)]
    for depth in range(5):
        points.extend(((depth, 4 - depth), (depth + 1, 4 - depth)))
    for depth in range(4, -1, -1):
        points.extend(((depth + 1, 5 + depth), (depth, 5 + depth)))
    return [
        (offset + (5 - x if forward else x), 6 + y) if horizontal
        else (6 + y, offset + (5 - x if forward else x))
        for x, y in points
    ]
