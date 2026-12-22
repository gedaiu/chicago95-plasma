"""The drop-down Shut Down dialogs at display scales the guests were never captured at. Only 125% has a native
120 DPI layout; every other scale shows the 96 DPI one enlarged."""

import json
import os
import subprocess
import sys

import pytest
from conftest import REPO

PROGRAM = """
import json, os, sys
from collections import Counter
from math import floor
sys.path.insert(0, str(__import__('pathlib').Path.cwd().parent / 'tests'))
import conftest
os.environ['QT_SCALE_FACTOR'] = sys.argv[1]
from PySide6.QtCore import QRect
from PySide6.QtWidgets import QApplication
import chicago95ui
app = chicago95ui.make_app('chicago95-shutdown')
shutdown = conftest.load_script('chicago95-shutdown')
scale = float(sys.argv[1])
dialog = shutdown.ShutDownDialog({'style': sys.argv[2], 'osName': 'Windows 2000'})
dialog.show()
app.processEvents()


def ink(image, band):
    colours = Counter(
        image.pixel(x, y) for y in range(band.top(), band.bottom() + 1) for x in range(band.left(), band.right() + 1)
    )
    return sum(colours.values()) - colours.most_common(1)[0][1]


def device(rect):
    return QRect(*(floor(length * scale) for length in rect.getRect()))


body = dialog.body.geometry()
whole = dialog.grab().toImage()
question = device(QRect(body.x() + 60, dialog.combo.geometry().y() + body.y() - 24, 260, 20))
description = device(QRect(body.x() + 60, dialog.combo.geometry().bottom() + body.y() + 8, 260, 34))
dialog.combo.showPopup()
app.processEvents()
popup = dialog.combo.view().window()
rows = popup.grab().toImage()
row_height = floor(shutdown.ClassicShutdownChoices.ROW_HEIGHT * scale)
print(json.dumps({
    'size': dialog.size().toTuple(),
    'question_is_written': ink(whole, question) > 200,
    'description_is_written': ink(whole, description) > 200,
    'list_frame_colours': sorted({
        *(rows.pixelColor(x, edge).name() for x in range(rows.width()) for edge in (0, rows.height() - 1)),
        *(rows.pixelColor(edge, y).name() for y in range(rows.height()) for edge in (0, rows.width() - 1)),
    }),
    'rows_written': [
        ink(rows, QRect(2, 1 + row * row_height, rows.width() - 4, row_height)) > 20
        for row in range(dialog.combo.count())
    ],
}))
"""

LOGICAL_SIZES = {"2000": [417, 269], "2001": [417, 247]}


def dialog_facts(style, scale):
    result = subprocess.run(
        [sys.executable, "-c", PROGRAM, scale, style],
        cwd=REPO,
        env={**os.environ, "QT_QPA_PLATFORM": "offscreen"},
        capture_output=True,
        text=True,
        check=False,
        timeout=120,
    )
    assert "Traceback" not in result.stderr, result.stderr
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout.splitlines()[-1])


@pytest.mark.parametrize("scale", ["1.5", "1.75", "2"])
@pytest.mark.parametrize("style", ["2000", "2001"])
def test_drop_down_dialog_writes_its_96_dpi_layout_and_every_choice_at_other_scales_than_125_percent(style, scale):
    facts = dialog_facts(style, scale)

    assert facts == {
        "size": LOGICAL_SIZES[style],
        "question_is_written": True,
        "description_is_written": True,
        "list_frame_colours": ["#000000"],
        "rows_written": [True] * len(facts["rows_written"]),
    }


@pytest.mark.parametrize("style", ["2000", "2001"])
def test_drop_down_dialog_writes_every_choice_at_100_percent(style):
    facts = dialog_facts(style, "1")

    assert facts == {
        "size": LOGICAL_SIZES[style],
        "question_is_written": True,
        "description_is_written": True,
        "list_frame_colours": ["#000000"],
        "rows_written": [True] * len(facts["rows_written"]),
    }
