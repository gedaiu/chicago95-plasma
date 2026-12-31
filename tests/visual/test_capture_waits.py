"""A picture is taken once the toolkit reports the state it shows, not after a fixed pause."""

import pytest
from capture_waits import hover_until_reported, presentation_is_overdue


class LossyPointer:
    """Loses the first moves onto the button, as a busy compositor does."""

    def __init__(self, report, lost):
        self.report, self.lost, self.moves = report, lost, []

    def __call__(self, point):
        self.moves.append(point)
        if point == "61,20" and self.moves.count(point) > self.lost:
            self.report.touch()


def hover(pointer, report):
    hover_until_reported("61,20", "790,550", report, pointer, attempts=3, patience=0.05)


def test_button_that_never_reports_the_pointer_fails_after_3_moves(tmp_path):
    report = tmp_path / "hovered"
    pointer = LossyPointer(report, lost=3)

    with pytest.raises(RuntimeError, match="No control reported the pointer at 61,20 after 3 moves"):
        hover(pointer, report)


def test_report_left_by_an_earlier_hover_does_not_count(tmp_path):
    report = tmp_path / "hovered"
    report.touch()

    with pytest.raises(RuntimeError, match="No control reported the pointer"):
        hover(LossyPointer(report, lost=3), report)


def test_lost_first_move_is_repeated_from_outside_the_button(tmp_path):
    report = tmp_path / "hovered"
    pointer = LossyPointer(report, lost=1)
    hover(pointer, report)

    assert pointer.moves == ["61,20", "790,550", "61,20"]


def test_reported_first_move_is_not_repeated(tmp_path):
    report = tmp_path / "hovered"
    pointer = LossyPointer(report, lost=0)
    hover(pointer, report)

    assert pointer.moves == ["61,20"]


@pytest.mark.parametrize(
    ("looks", "seconds", "overdue"),
    [
        pytest.param(2, 60, False, id="2-slow-screenshots-in-60-seconds"),
        pytest.param(40, 14, False, id="40-quick-screenshots-in-14-seconds"),
        pytest.param(10, 15, True, id="10-screenshots-in-15-seconds"),
    ],
)
def test_window_is_overdue_after_both_10_screenshots_and_15_seconds(looks, seconds, overdue):
    assert presentation_is_overdue(looks, seconds) is overdue
