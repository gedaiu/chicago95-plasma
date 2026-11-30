import json
from base64 import b64decode, b64encode
from io import BytesIO

import numpy as np
import pytest
from original_pixels import compare
from PIL import Image
from report import measurements
from tolerance_editor import collect, publish_run, valid_entry
from visual_tolerances import approval_for, tolerance_for, tolerance_map


def test_retired_win95_gtk4_navigation_is_omitted_from_old_captures(tmp_path):
    retired = "win95/file-manager/gtk4/navigation"
    caption = "win95/file-manager/gtk4/caption-seam"
    native = Image.new("RGB", (2, 1))
    rendered = Image.new("RGB", (2, 1), "#ffffff")
    for case in (retired, caption):
        directory = tmp_path / "visual" / case
        directory.mkdir(parents=True)
        with pytest.raises(pytest.fail.Exception):
            compare(native, rendered, directory / "comparison.png", record_metrics=True)
    assert set(collect([tmp_path])) == {caption}
    assert [key.parent.as_posix() for _, _, key, _ in measurements(tmp_path)] == [caption]


def test_editor_includes_exact_matches(tmp_path):
    case = "win95/run/qt"
    directory = tmp_path / "visual" / case
    directory.mkdir(parents=True)
    captured = Image.new("RGB", (3, 1), "#c0c0c0")
    captured.save(directory / "rendered.png")
    compare(captured, captured, directory / "comparison.png", record_metrics=True)

    result = collect([tmp_path])[case]
    assert result["changed"] == 0
    assert result["passed"]
    with Image.open(BytesIO(b64decode(result["images"]["panel"]))) as panel:
        assert panel.size == (9, 1)
        assert np.asarray(panel)[0].tolist() == [[192, 192, 192]] * 6 + [[0, 0, 0]] * 3


def test_record_only_comparison_publishes_a_differing_window_as_failed(tmp_path):
    case = "win95/widget-gallery/gtk3/active"
    output = tmp_path / "visual" / case / "comparison.png"
    output.parent.mkdir(parents=True)
    original = Image.new("RGB", (2, 1))
    rendered = original.copy()
    rendered.putpixel((0, 0), (1, 0, 0))
    compare(original, rendered, output, record_metrics=True, assert_match=False)

    record = collect([tmp_path])[case]
    assert record["changed"] == 1
    assert not record["passed"]


def test_editor_uses_latest_measured_result_even_when_a_passing_capture_differs(tmp_path):
    case = "win95/run/qt"
    reference = Image.new("RGB", (2, 1))
    rendered = reference.copy()
    rendered.putpixel((0, 0), (1, 0, 0))
    failed_run, passing_run = tmp_path / "failed", tmp_path / "passing"
    for run in (failed_run, passing_run):
        (run / "visual" / case).mkdir(parents=True)
    with pytest.raises(pytest.fail.Exception, match="1/2 pixels differ"):
        compare(reference, rendered, failed_run / "visual" / case / "comparison.png", record_metrics=True)
    compare(
        reference, rendered, passing_run / "visual" / case / "comparison.png",
        tolerance=np.ones((1, 2), dtype=np.uint8), record_metrics=True,
    )

    passed = collect([failed_run, passing_run])[case]
    assert passed["changed"] == 1 and passed["passed"]
    assert not collect([passing_run, failed_run])[case]["passed"]


def test_editor_publishes_each_cases_latest_result_including_geometry_failures(tmp_path):
    reference = Image.new("RGB", (3, 1), "#c0c0c0")
    latest = tmp_path / "published"
    size_case = "win95/run/qt"
    other_case = "win98/run/qt"
    first, second = tmp_path / "first", tmp_path / "second"
    for case in (size_case, other_case):
        directory = first / "visual" / case
        directory.mkdir(parents=True)
        compare(reference, reference, directory / "comparison.png", record_metrics=True)
    publish_run(first, latest)
    directory = second / "visual" / size_case
    directory.mkdir(parents=True)
    with pytest.raises(pytest.fail.Exception, match="Reference size"):
        compare(reference, reference.crop((0, 0, 2, 1)), directory / "comparison.png", record_metrics=True)
    publish_run(second, latest)

    cases = collect([latest])
    assert cases[other_case]["passed"]
    assert not cases[size_case]["passed"]  # The common pixels still match.
    assert cases[size_case]["changed"] == 0
    assert cases[size_case]["size"] == [3, 1] and cases[size_case]["renderedSize"] == [2, 1]
    with Image.open(BytesIO(b64decode(cases[size_case]["images"]["rendered"]))) as image:
        assert image.size == (2, 1)
    assert not (latest / "visual" / size_case / "comparison.png").exists()


def test_reviewed_region_allows_only_its_channel_limit(tmp_path, monkeypatch):
    directory = tmp_path / "visual/win7/caption/kwin/mattes/blue/buttons"
    directory.mkdir(parents=True)
    output = directory / "comparison.png"
    reference = Image.new("RGB", (3, 1))
    rendered = reference.copy()
    rendered.putpixel((0, 0), (8, 1, 2))
    case = directory.relative_to(tmp_path / "visual").as_posix()
    policy = tmp_path / "review.json"
    policy.write_text(json.dumps({"version": 1, "cases": {case: {
        "size": [3, 1],
        "review": {"status": "approved", "comment": "The image looks right."},
        "regions": [{"x": 0, "y": 0, "width": 1, "height": 1, "max_channel_delta": 8}],
    }}}))

    with pytest.raises(pytest.fail.Exception, match="1/3 pixels differ"):
        compare(reference, rendered, output)

    monkeypatch.setenv("CHICAGO95_VISUAL_TOLERANCES", str(policy))
    tolerance = tolerance_for(directory, reference.size)
    compare(reference, rendered, output, record_metrics=True, tolerance=tolerance)
    metrics = json.loads(output.with_suffix(".metrics.json").read_text())
    assert metrics["changed_pixels"] == 1
    assert metrics["pixels_over_tolerance"] == 0

    rendered.putpixel((0, 0), (8, 9, 2))
    rendered.putpixel((1, 0), (1, 0, 0))
    with pytest.raises(pytest.fail.Exception, match="2/3 pixels exceed tolerance"):
        compare(reference, rendered, output, tolerance=tolerance)


def test_overlapping_exact_region_and_existing_comparison_mask(tmp_path):
    reference = Image.new("RGB", (3, 1))
    rendered = Image.new("RGB", (3, 1), (10, 10, 10))
    regions = [
        {"x": 0, "y": 0, "width": 2, "height": 1, "max_channel_delta": 255},
        {"x": 1, "y": 0, "width": 1, "height": 1, "max_channel_delta": 0},
    ]
    tolerance = tolerance_map(reference.size, regions)
    output = tmp_path / "comparison.png"
    with pytest.raises(pytest.fail.Exception, match="2/3 pixels exceed tolerance"):
        compare(reference, rendered, output, tolerance=tolerance)
    compare(reference, rendered, output, np.array([[True, False, False]]), tolerance=tolerance)

    with pytest.raises(pytest.fail.Exception, match="Reference size"):
        compare(reference, rendered.crop((0, 0, 1, 1)), output, tolerance=tolerance)


def test_approval_matches_reviewed_pixels_and_keeps_windows_colors_valid(tmp_path, monkeypatch):
    directory = tmp_path / "visual/win7/caption/gtk4/hover/close"
    directory.mkdir(parents=True)
    output = directory / "comparison.png"
    reference = Image.new("RGB", (3, 1), (20, 20, 20))
    rendered = reference.copy()
    rendered.putpixel((1, 0), (30, 23, 20))
    captured = Image.new("RGB", (6, 1))
    captured.paste(reference)
    captured.paste(rendered, (3, 0))
    stream = BytesIO()
    captured.save(stream, format="PNG")
    entry = {
        "size": [3, 1], "regions": [],
        "review": {"status": "approved", "comment": "Accept the current caption."},
        "approved_pixels": b64encode(stream.getvalue()).decode(),
    }
    assert valid_entry(entry, [3, 1])
    assert not valid_entry({**entry, "approved_pixels": "bad"}, [3, 1])
    assert not valid_entry({**entry, "review": {"status": "rejected", "comment": ""}}, [3, 1])
    policy = tmp_path / "policy.json"
    case = directory.relative_to(tmp_path / "visual").as_posix()
    policy.write_text(json.dumps({"version": 1, "cases": {case: entry}}))
    monkeypatch.setattr("visual_tolerances.DEFAULT_POLICY", policy)
    monkeypatch.delenv("CHICAGO95_VISUAL_TOLERANCES", raising=False)

    approval = approval_for(directory, reference)
    assert tolerance_for(directory, reference.size) is None
    compare(reference, rendered, output, approval=approval, record_metrics=True)
    assert json.loads(output.with_suffix(".metrics.json").read_text())["pixels_over_tolerance"] == 0
    compare(reference, reference, output, approval=approval)

    rendered.putpixel((0, 0), (21, 20, 20))
    rendered.putpixel((1, 0), (23, 30, 20))
    with pytest.raises(pytest.fail.Exception, match="2/3 pixels exceed tolerance"):
        compare(reference, rendered, output, approval=approval)
    with pytest.raises(pytest.fail.Exception, match="Reference size"):
        compare(reference, rendered.crop((0, 0, 2, 1)), output, approval=approval)
    assert approval_for(directory.parent, reference) is None
    assert approval_for(directory, rendered) is None
    monkeypatch.setenv("CHICAGO95_VISUAL_TOLERANCES", "")
    assert approval_for(directory, reference) is None


def test_sidebar_count_applies_regions_and_approval_only_inside_compared_pixels(tmp_path):
    from tolerance_editor import remaining_count

    directory = tmp_path / "visual/win98/control-panel/qt"
    directory.mkdir(parents=True)
    reference = Image.new("RGB", (4, 1))
    rendered = Image.new("RGB", reference.size, (20, 0, 0))
    mask = np.array([[True, True, True, False]])
    with pytest.raises(pytest.fail.Exception):
        compare(reference, rendered, directory / "comparison.png", mask, record_metrics=True)
    case = collect([tmp_path], embed=False)["win98/control-panel/qt"]
    entry = {"regions": [{"x": 0, "y": 0, "width": 1, "height": 1, "max_channel_delta": 20}]}
    assert remaining_count(case, entry) == 2

    approved = Image.new("RGB", (8, 1))
    approved.putpixel((5, 0), (20, 0, 0))
    def encode(image):
        stream = BytesIO()
        image.save(stream, format="PNG")
        return b64encode(stream.getvalue()).decode()

    entry.update(review={"status": "approved"}, approved_pixels=encode(approved))
    assert remaining_count(case, entry) == 1
    approved.putpixel((0, 0), (1, 0, 0))
    entry["approved_pixels"] = encode(approved)
    assert remaining_count(case, entry) == 2
