"""Translate gallery allocations onto the output pixel grid."""

import math
from itertools import product


def pixels(value, scale):
    shifted = value * scale + 0.5
    # A surface origin obtained by division by the output scale may be a
    # repeating binary fraction. Treat numerical noise at an exact rounding
    # boundary as a tie, consistently for both ends of the same allocation.
    boundary = round(shifted)
    if math.isclose(shifted, boundary, rel_tol=0, abs_tol=1e-9):
        return boundary
    return math.floor(shifted)


def device_bounds(rect, scale, origin):
    x, y, width, height = rect
    x0, y0 = origin
    left, top = pixels(x0 + x, scale), pixels(y0 + y, scale)
    right = pixels(x0 + x + width, scale)
    bottom = pixels(y0 + y + height, scale)
    return left - pixels(x0, scale), top - pixels(y0, scale), right - left, bottom - top


def match_device_width(x, width, scale, origin):
    """Keep the Windows span where GTK 3 can place an integer allocation."""
    expected_width = pixels(x + width, scale) - pixels(x, scale)
    for candidate in (x, x - 1, x + 1, x - 2, x + 2):
        left = pixels(origin + candidate, scale)
        right = pixels(origin + candidate + width, scale)
        if right - left == expected_width:
            return candidate
    return x


def fit_axis(start, extent, expected_start, expected_extent, origin, scale, *, minimum=1, fixed_start=False):
    """Choose the closest logical allocation that paints the native pixel span."""
    logical_extent = expected_extent / scale
    widths = {math.floor(logical_extent), math.ceil(logical_extent)}
    origin_pixel = pixels(origin, scale)
    positions = (start,) if fixed_start else range(start - 2, start + 3)
    candidates = []
    for leading, size in product(positions, widths):
        painted_start = pixels(origin + leading, scale)
        painted_end = pixels(origin + leading + size, scale)
        if size >= max(1, minimum) and painted_end - painted_start == expected_extent:
            displacement = abs(painted_start - origin_pixel - expected_start)
            candidates.append((displacement, abs(leading - start), abs(size - extent), leading, size))
    if candidates:
        return min(candidates)[-2:]
    return start, extent


def fit_control(rect, expected, origin, scale, minimum=(1, 1)):
    x, y, width, height = rect
    left, top, target_width, target_height = expected
    x, width = fit_axis(x, width, left, target_width, origin[0], scale, minimum=minimum[0])
    y, height = fit_axis(y, height, top, target_height, origin[1], scale, minimum=minimum[1])
    return x, y, width, height


def fit_device_axis(expected_start, expected_extent, origin, scale, *, minimum=1):
    """Start a GTK 4 allocation on the native pixel: its position may be fractional, its extent is whole.

    The third value is the overhang, the part of that whole extent past the native span.
    """
    start = (pixels(origin, scale) + expected_start) / scale - origin
    size = max(math.ceil(expected_extent / scale - 1e-9), minimum)
    return start, size, size - expected_extent / scale


def fit_device_control(expected, origin, scale, minimum=(1, 1)):
    left, top, width, height = expected
    x, width, right = fit_device_axis(left, width, origin[0], scale, minimum=minimum[0])
    y, height, bottom = fit_device_axis(top, height, origin[1], scale, minimum=minimum[1])
    return (x, y, width, height), (right, bottom)


def whole_pixels(gap):
    # Two logical pixels are 2.5 device pixels at 125%: a classic two-pixel bevel stays two pixels.
    return math.ceil(gap - 0.5 - 1e-6)


def snap_child_span(parent_layout, parent_painted, child_layout):
    """The whole device pixels a child paints, once its parent paints parent_painted of its layout span."""
    lead = whole_pixels(child_layout[0] - parent_layout[0])
    trail = whole_pixels(parent_layout[1] - child_layout[1])
    extent = math.floor(child_layout[1] - child_layout[0] + 1e-6)
    narrow = 2 * (child_layout[1] - child_layout[0]) < parent_layout[1] - parent_layout[0]
    if narrow and parent_layout[1] - child_layout[1] < child_layout[0] - parent_layout[0]:
        end = parent_painted[1] - trail
        return end - extent, end
    start = parent_painted[0] + lead
    return start, min(start + extent, parent_painted[1] - trail)


def range_thumb(track, length, fraction):
    """A thumb on the device grid; GTK itself truncates both of its ends to logical pixels."""
    first = math.floor(track[0] + (track[1] - track[0] - length) * fraction + 0.5)
    return first, first + math.floor(length + 0.5)


# GTK measures in single precision, which leaves a fractional extent of some hundreds of pixels a few millionths short.
MEASURED_PRECISION = 1e-3


def whole_device_pixels(extent, scale):
    return math.floor(extent * scale + MEASURED_PRECISION)


def device_overhang(extent, scale):
    """How far a box passes its last whole device pixel, in logical pixels."""
    return max(0, extent - whole_device_pixels(extent, scale) / scale)
