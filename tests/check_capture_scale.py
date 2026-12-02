"""Verify the real nested compositor scale before visual fixtures start."""

import json
import math
import os
import sys
from pathlib import Path


def verify_output_scale(configuration, expected):
    outputs = [output for output in configuration["outputs"] if output["enabled"] and output["connected"]]
    if len(outputs) != 1:
        raise ValueError(f"Expected a single active capture output; found {len(outputs)}")
    actual = float(outputs[0]["scale"])
    if not math.isclose(actual, expected, rel_tol=0, abs_tol=0.0001):
        raise ValueError(f"Capture DPI mismatch: expected {expected * 96:g} DPI, got {actual * 96:g} DPI")
    return actual


def configure_offscreen_scale(scale):
    """Make the synthetic display and the app's font DPI selection agree."""
    import chicago95ui

    scale = float(scale)
    os.environ["QT_SCALE_FACTOR"] = str(scale)
    chicago95ui.detect_scale = lambda: str(scale)
    chicago95ui.screen_scale.cache_clear()


def verify_offscreen_scale(app, expected):
    actual = app.primaryScreen().devicePixelRatio()
    if not math.isclose(actual, float(expected), rel_tol=0, abs_tol=0.0001):
        raise ValueError(f"Qt capture DPI mismatch: expected {float(expected) * 96:g}, got {actual * 96:g}")
    return actual


if __name__ == "__main__":
    configuration = json.load(sys.stdin)
    expected = float(sys.argv[1])
    actual = verify_output_scale(configuration, expected)
    Path(sys.argv[2]).write_text(json.dumps({"scale": actual, "dpi": actual * 96}) + "\n")
