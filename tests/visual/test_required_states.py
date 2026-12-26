"""The finite list of native states every theme is compared on, and the check that finds the ones still missing."""

import re
from pathlib import Path

import pytest
from required_states import REQUIRED_STATES, missing_states

PARITY = (Path(__file__).parent / "parity.py").read_text()
THEMES = ("win95", "win98", "win2k", "winxp-classic", "winxp", "win7")


def test_missing_states_names_the_state_and_the_case_when_nothing_is_collected():
    required = {"run": {"empty": "test_run[win95-empty]"}}

    assert missing_states(required, set()) == ["run: empty (test_run[win95-empty])"]


def test_missing_states_ignores_a_case_collected_for_another_theme():
    required = {"run": {"empty": "test_run[win95-empty]"}}

    assert missing_states(required, {"test_run[win98-empty]"}) == ["run: empty (test_run[win95-empty])"]


def test_missing_states_is_empty_when_every_case_is_collected():
    required = {"run": {"empty": "test_run[win95-empty]"}, "desktop": {"idle": "test_desktop[win95]"}}

    assert missing_states(required, {"test_run[win95-empty]", "test_desktop[win95]"}) == []


@pytest.mark.parametrize("theme", THEMES)
def test_every_required_case_names_a_function_of_the_parity_suite(theme):
    cases = [case for states in REQUIRED_STATES[theme].values() for case in states.values()]
    functions = {case.partition("[")[0] for case in cases}

    assert sorted(name for name in functions if not re.search(rf"^def {name}\(", PARITY, re.M)) == []


@pytest.mark.parametrize("theme", THEMES)
def test_no_two_required_states_of_a_theme_share_a_case(theme):
    cases = [case for states in REQUIRED_STATES[theme].values() for case in states.values()]

    assert sorted({case for case in cases if cases.count(case) > 1}) == []
