"""Waits for the state a capture is about to photograph."""

import subprocess
import sys
import time
from pathlib import Path

LOOK_EVERY = 25


def hover_until_reported(point, away, report, move, attempts=10, patience=2.0):
    """Move onto a control until it reports the pointer; a move the compositor lost is made again from outside."""
    report.unlink(missing_ok=True)
    for attempt in range(attempts):
        if attempt:
            move(away)
        move(point)
        deadline = time.monotonic() + patience
        while time.monotonic() < deadline:
            if report.exists():
                return
            time.sleep(0.02)
    raise RuntimeError(f"No control reported the pointer at {point} after {attempts} moves")


def presentation_is_overdue(looks, seconds):
    """A slow screenshot tool alone never uses up a window's time to appear."""
    return looks >= 10 and seconds >= 15


def once_active(window, later, settle, proceed, looks=400):
    """Call `proceed` `settle` milliseconds after the window turns active, or after the last look.

    An inactive window wears the faded caption buttons.
    """
    if looks and not window.is_active():
        later(LOOK_EVERY, lambda: once_active(window, later, settle, proceed, looks - 1))
        return
    later(settle, proceed)


if __name__ == "__main__":
    eis_pointer, point, away, report = sys.argv[1:]
    hover_until_reported(
        point,
        away,
        Path(report),
        lambda target: subprocess.run([sys.executable, eis_pointer, f"move:{target}"], check=True),
    )
