"""Pictures of GTK windows wait for the compositor to make the window active."""

from capture_waits import once_active


class Clock:
    def __init__(self):
        self.waits = []
        self.due = []

    def later(self, milliseconds, step):
        self.waits.append(milliseconds)
        self.due.append(step)

    def run(self):
        while self.due:
            self.due.pop(0)()


class Window:
    def __init__(self, looks_until_active):
        self.looks_left = looks_until_active

    def is_active(self):
        self.looks_left -= 1
        return self.looks_left < 0


def taken_after(looks_until_active):
    clock, pictures = Clock(), []
    once_active(Window(looks_until_active), clock.later, 200, lambda: pictures.append("taken"), looks=5)
    clock.run()
    return clock.waits, pictures


def test_a_window_inactive_for_three_looks_is_pictured_200_ms_after_the_fourth():
    assert taken_after(3) == ([25, 25, 25, 200], ["taken"])


def test_a_window_never_activated_is_still_pictured_after_the_last_look():
    assert taken_after(1000) == ([25, 25, 25, 25, 25, 200], ["taken"])


def test_an_active_window_is_pictured_after_200_ms():
    assert taken_after(0) == ([200], ["taken"])
