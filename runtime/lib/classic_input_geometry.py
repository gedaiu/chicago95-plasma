"""Shared small stepped arrow geometry for Classic input controls."""


def triangle_rows(width, *, upward=False):
    """Return (row, inset, span) of a centered, odd-width triangular arrow."""
    depth = (width + 1) // 2
    return tuple(
        (row, inset, width - 2 * inset) for row, inset in enumerate(reversed(range(depth)) if upward else range(depth))
    )


def triangle_path(width, x=0, y=0, *, upward=False):
    """Draw the single outline of the arrow, without raster or individual pixel assets."""
    rows = triangle_rows(width, upward=upward)
    first, *rest = rows
    result = [f"M{x + first[1]} {y}H{x + first[1] + first[2]}"]
    for row, inset, span in rest:
        result.append(f"V{y + row}H{x + inset + span}")
    last = rows[-1]
    result.append(f"V{y + len(rows)}H{x + last[1]}")
    for row, inset, _ in reversed(rows[:-1]):
        result.append(f"V{y + row + 1}H{x + inset}")
    return "".join(result) + "z"


def classic_password_character(look, *, gtk=False):
    """Choose the Classic mask glyph at the toolkit's native font size."""
    if look not in ("2001", "luna"):
        return "*"
    # GTK's font metrics give Luna's bullet the closer round mark; Qt's Windows style and XP Classic's linked
    # field strike have the black circle at its native text advance.
    return "\u2022" if gtk and look == "luna" else "\u25cf"
