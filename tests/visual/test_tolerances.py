import json
import os
import shutil
import subprocess
import sys
from base64 import b64decode, b64encode
from io import BytesIO
from pathlib import Path

import numpy as np
import pytest
from original_pixels import compare
from PIL import Image
from report import measurements
from tolerance_editor import CHECKOUT, collect, publish_run, valid_entry
from visual_tolerances import approval_drift_for, approval_for, tolerance_for, tolerance_map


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


@pytest.mark.parametrize("server", (False, True))
def test_family_editor_is_embedded_in_server_and_standalone_exports(server):
    from tolerance_editor import render_page

    page = render_page({}, server=server)
    assert 'id="family-mode"' in page and 'id="matrix-content"' in page
    assert "function componentFamilies(" in page
    assert "/* MATRIX */" not in page


@pytest.mark.skipif(not shutil.which("node"), reason="Node is needed to exercise the browser's family grouping")
def test_family_grouping_preserves_components_states_and_renderer_filters():
    page = Path(__file__).with_name("tolerance_editor.html").read_text()
    logic = page.split("/* MATRIX START */", 1)[1].split("/* MATRIX END */", 1)[0]
    script = """
import assert from "node:assert/strict";
import { runInNewContext } from "node:vm";
const context = { location: { search: "" }, URLSearchParams };
runInNewContext(JSON.parse(process.argv[1]), context);
const grouped = (ids, ...filters) =>
    JSON.parse(JSON.stringify([...context.componentFamilies(ids, ...filters)].map(
        ([key, variants]) => [key, variants.map(variant => variant.id)])));
const ids = ["win95/caption/gtk3/hover/maximize", "win98/caption/gtk4/hover/maximize",
    "winxp/caption/kwin/hover/maximize", "win95/caption/gtk3/pressed/maximize",
    "win2k/caption/kwin/hover/maximize/rasterization"];
const all = new Map(grouped(ids));
assert.deepEqual(all.get("caption/hover/maximize"), ids.slice(0,3));
assert.deepEqual(all.get("caption/pressed/maximize"), [ids[3]]);
assert.deepEqual(all.get("caption/hover/maximize/rasterization"), [ids[4]]);
assert.deepEqual(new Map(grouped(ids, "classic")).get("caption/hover/maximize"), ids.slice(0,2));
assert.deepEqual(new Map(grouped(ids, "all", "gtk4")).get("caption/hover/maximize"), [ids[1]]);
assert.equal(context.familyCoordinates("win95/start-menu/programs-popup").renderer, "qt");
assert.deepEqual(JSON.parse(JSON.stringify(context.familyCoordinates("win95/boot/first-frame"))), {
    theme: "win95", renderer: "capture", topic: "boot", family: "boot/first-frame"
});
"""
    subprocess.run(["node", "--input-type=module", "-e", script, json.dumps(logic)], check=True)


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


def test_editor_keeps_previous_captures_after_temporary_files_are_removed(tmp_path, monkeypatch):
    monkeypatch.setenv("TMPDIR", str(tmp_path))
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    previous = tmp_path / f"chicago95-visual-{os.getuid()}-{CHECKOUT}"
    case = "win98/caption/kwin/cancelled/close"
    directory = previous / "visual" / case
    directory.mkdir(parents=True)
    reference = Image.new("RGB", (2, 1))
    render = Image.new("RGB", (2, 1), "#ffffff")
    compare(reference, render, directory / "comparison.png", record_metrics=True, assert_match=False)

    output = tmp_path / "editor.html"
    command = [sys.executable, str(Path(__file__).with_name("tolerance_editor.py")), "--output", str(output)]
    subprocess.run(command, check=True)
    original_page = output.read_bytes()
    assert b64encode((directory / "comparison.png").read_bytes()) in original_page

    shutil.rmtree(previous)
    subprocess.run(command, check=True)
    assert output.read_bytes() == original_page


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
        reference,
        rendered,
        passing_run / "visual" / case / "comparison.png",
        tolerance=np.ones((1, 2), dtype=np.uint8),
        record_metrics=True,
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
    policy.write_text(
        json.dumps(
            {
                "version": 1,
                "cases": {
                    case: {
                        "size": [3, 1],
                        "review": {"status": "approved", "comment": "The image looks right."},
                        "regions": [{"x": 0, "y": 0, "width": 1, "height": 1, "max_channel_delta": 8}],
                    }
                },
            }
        )
    )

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


def approved_entry(reference, rendered, **fields):
    captured = Image.new("RGB", (2 * reference.width, reference.height))
    captured.paste(reference)
    captured.paste(rendered, (reference.width, 0))
    stream = BytesIO()
    captured.save(stream, format="PNG")
    return {
        "size": list(reference.size),
        "regions": [],
        "review": {"status": "approved", "comment": "Accept the live capture."},
        "approved_pixels": b64encode(stream.getvalue()).decode(),
        **fields,
    }


def test_approval_matches_reviewed_pixels_and_keeps_windows_colors_valid(tmp_path, monkeypatch):
    directory = tmp_path / "visual/win7/caption/gtk4/hover/close"
    directory.mkdir(parents=True)
    output = directory / "comparison.png"
    reference = Image.new("RGB", (3, 1), (20, 20, 20))
    rendered = reference.copy()
    rendered.putpixel((1, 0), (30, 23, 20))
    entry = approved_entry(reference, rendered)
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


@pytest.mark.parametrize("drift", [-1, 256, 1.0, True, "1"])
def test_entry_with_an_approved_drift_outside_0_to_255_levels_is_invalid(drift):
    reference = Image.new("RGB", (3, 1), (20, 20, 20))
    assert not valid_entry(approved_entry(reference, reference, approved_drift=drift), [3, 1])


def test_entry_with_an_approved_drift_and_no_approved_pixels_is_invalid():
    assert not valid_entry({"size": [3, 1], "regions": [], "approved_drift": 1}, [3, 1])


def test_approved_drift_of_1_level_accepts_a_render_1_level_from_the_approved_pixels_and_fails_at_2(
    tmp_path, monkeypatch
):
    from tolerance_editor import remaining_count

    directory = tmp_path / "visual/win7/desktop/plasma/idle"
    directory.mkdir(parents=True)
    output = directory / "comparison.png"
    reference = Image.new("RGB", (3, 1), (20, 20, 20))
    approved = reference.copy()
    approved.putpixel((1, 0), (30, 23, 20))
    entry = approved_entry(reference, approved, approved_drift=1)
    assert valid_entry(entry, [3, 1])
    policy = tmp_path / "policy.json"
    policy.write_text(json.dumps({"version": 1, "cases": {"win7/desktop/plasma/idle": entry}}))
    monkeypatch.setattr("visual_tolerances.DEFAULT_POLICY", policy)
    monkeypatch.delenv("CHICAGO95_VISUAL_TOLERANCES", raising=False)
    approval = approval_for(directory, reference)
    assert approval_drift_for(directory) == 1
    assert approval_drift_for(directory.parent) == 0

    drifted = reference.copy()
    drifted.putpixel((1, 0), (31, 22, 20))
    with pytest.raises(pytest.fail.Exception, match="1/3 pixels exceed tolerance"):
        compare(reference, drifted, output, approval=approval, record_metrics=True)
    compare(reference, drifted, output, approval=approval, approval_drift=1, record_metrics=True)
    assert remaining_count(collect([tmp_path], embed=False)["win7/desktop/plasma/idle"], entry) == 0

    drifted.putpixel((1, 0), (32, 23, 20))
    with pytest.raises(pytest.fail.Exception, match="1/3 pixels exceed tolerance"):
        compare(reference, drifted, output, approval=approval, approval_drift=1, record_metrics=True)
    assert remaining_count(collect([tmp_path], embed=False)["win7/desktop/plasma/idle"], entry) == 1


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


def test_issue_archive_preserves_before_pixels_and_validates_target(tmp_path):
    from tolerance_editor import archive_capture, history_directory, valid_issue

    key = "win95/caption/gtk3/hover"
    directory = tmp_path / "visual" / key
    directory.mkdir(parents=True)
    reference = Image.new("RGB", (3, 2), "white")
    first = Image.new("RGB", (3, 2), "red")
    with pytest.raises(pytest.fail.Exception):
        compare(reference, first, directory / "comparison.png", record_metrics=True)
    case = collect([tmp_path], embed=False)[key]
    revision = case["revision"]
    policy = tmp_path / "policy.json"
    issue = {
        "category": "blur",
        "status": "open",
        "scope": "capture",
        "text": "Soft edge",
        "targets": [
            {
                "case": key,
                "revision": revision,
                "source": "rendered",
                "size": [3, 2],
                "box": {"x": 1, "y": 0, "width": 2, "height": 2},
            }
        ],
    }
    assert valid_issue(issue)
    archive_capture(policy, key, case, revision)
    saved = history_directory(policy, key, revision)
    assert Image.open(saved / "rendered.png").tobytes() == first.tobytes()
    with pytest.raises(pytest.fail.Exception):
        compare(reference, Image.new("RGB", (3, 2), "blue"), directory / "comparison.png", record_metrics=True)
    archive_capture(policy, key, collect([tmp_path], embed=False)[key], revision)
    assert Image.open(saved / "rendered.png").tobytes() == first.tobytes()
    issue["status"] = "needs-verification"
    assert valid_issue(issue)
    issue["targets"][0]["box"]["width"] = 3
    assert not valid_issue(issue)
    with pytest.raises(ValueError):
        history_directory(policy, key, "../../bad")


def test_expected_capture_inventory_includes_missing_renderer_and_theme_variants():
    from coverage_inventory import expected_captures

    expected = expected_captures()
    themes = {"win95", "win98", "win2k", "winxp-classic", "winxp", "win7"}
    assert {case.split("/")[0] for case in expected} == themes
    assert "win95/boot/plymouth/phase-03" in expected
    assert "win98/boot/qt/strip-019" in expected
    assert "win2k/boot/plymouth/strip-159" in expected
    assert "win7/boot/qt/animation-047" in expected
    for theme in themes:
        for renderer in ("kwin", "svg", "gtk3", "gtk4"):
            assert f"{theme}/caption/{renderer}/hover/maximize" in expected
        assert f"{theme}/window-frame/kwin/active/title-bar" in expected
        assert f"{theme}/control-panel/qt" in expected
        assert f"{theme}/boot/plymouth/frame" in expected
        assert any(case.startswith(f"{theme}/lock-screen/qt/") for case in expected)
        assert any(case.startswith(f"{theme}/lock-screen/plasma/") for case in expected)
        assert f"{theme}/caption/gtk3/cancelled/close" in expected
        assert f"{theme}/caption/gtk4/cancelled/close" in expected
        assert f"{theme}/widget-controls/kwin/entry/text" not in expected


@pytest.mark.skipif(not shutil.which("node"), reason="Node is needed to exercise coverage accounting")
def test_missing_capture_is_not_counted_as_passed_or_failed():
    page = Path(__file__).with_name("tolerance_editor.html").read_text()
    logic = page.split("/* MATRIX START */", 1)[1].split("/* MATRIX END */", 1)[0]
    script = """
import assert from "node:assert/strict";
import { runInNewContext } from "node:vm";
const captures = {pass:{changed:0},fail:{changed:3}};
const context = {location:{search:""}, URLSearchParams,captures,counts:new Map(),
    capturePassed:id=>id==="pass"};
runInNewContext(JSON.parse(process.argv[1]),context);
const summary = context.familySummary([{id:"pass"},{id:"fail"},{id:"missing"}]);
assert.deepEqual(JSON.parse(JSON.stringify(summary)),{failed:1,missing:1,pixels:3,mismatches:0});
"""
    subprocess.run(["node", "--input-type=module", "-e", script, json.dumps(logic)], check=True)


@pytest.mark.skipif(not shutil.which("node"), reason="Node is needed to exercise native pixel zoom")
def test_native_zoom_compensates_for_physical_screen_scale():
    page = Path(__file__).with_name("tolerance_editor.html").read_text()
    logic = page.split("/* MATRIX START */", 1)[1].split("/* MATRIX END */", 1)[0]
    script = """
import assert from "node:assert/strict";
import { runInNewContext } from "node:vm";
const context = {location:{search:""},URLSearchParams};
runInNewContext(JSON.parse(process.argv[1]),context);
for (const dpi of [1, 1.25, 1.5, 2]) {
    assert.equal(context.nativeZoomRatio("1", dpi) * dpi, 1);
    assert.equal(context.nativeZoomRatio("2", dpi) * dpi, 2);
}
"""
    subprocess.run(["node", "--input-type=module", "-e", script, json.dumps(logic)], check=True)


@pytest.mark.skipif(not shutil.which("node"), reason="Node is needed to exercise the pixel editor")
def test_clear_all_pixels_removes_only_current_mask_and_can_be_undone():
    page = Path(__file__).with_name("tolerance_editor.html").read_text()
    logic = page.split("function clearPaintedPixels()", 1)[1].split("for (const canvas of canvases)", 1)[0]
    script = """
import assert from "node:assert/strict";
import { runInNewContext } from "node:vm";
const rule = {x:0,y:0,width:2,height:1,max_channel_delta:255};
const entry = {size:[2,1],regions:[rule],review:{status:"approved"},annotations:[{text:"Keep me"}]};
const picture = {width:2,height:1,tolerance:new Uint8Array([255,255]),undo:[]};
const elements = {"clear-pixels":{},undo:{}};
let saved = 0;
const context = {picture, elements, policy:{cases:{a:entry,b:{regions:[rule]}}},
    key:"a",stroke:null,cursor:null,matrixSignature:"old",
    discardEmptyEntry(){},recount(){},refresh(){},save(){saved++},syncCaptureVisibility(){},
    applyMask(){picture.tolerance.fill(255)}};
runInNewContext("function clearPaintedPixels()"+JSON.parse(process.argv[1]),context);
elements["clear-pixels"].onclick();
assert.equal(entry.regions.length,0);
assert.deepEqual([...picture.tolerance],[0,0]);
assert.equal(entry.review.status,"approved");
assert.equal(entry.annotations[0].text,"Keep me");
assert.equal(context.policy.cases.b.regions.length,1);
elements.undo.onclick();
assert.equal(entry.regions[0],rule);
assert.deepEqual([...picture.tolerance],[255,255]);
assert.equal(saved,2);
"""
    subprocess.run(["node", "--input-type=module", "-e", script, json.dumps(logic)], check=True)


def test_comparison_records_matching_dpi_and_rejects_mismatched_dpi(tmp_path):
    path = tmp_path / "visual/win95/caption/gtk3/rest/minimize"
    path.mkdir(parents=True)
    reference = Image.new("RGB", (2, 1), "white")
    with pytest.raises(ValueError, match="Windows 120 DPI, Linux 96 DPI"):
        compare(reference, reference, path / "comparison.png", record_metrics=True, dpi=(120, 96))
    assert not (path / "comparison.metrics.json").exists()
    compare(reference, reference, path / "comparison.png", record_metrics=True, dpi=(120, 120))
    case = collect([tmp_path])["win95/caption/gtk3/rest/minimize"]
    assert case["referenceDpi"] == case["renderedDpi"] == 120


def test_live_publication_does_not_replace_newer_capture(tmp_path):
    from tolerance_editor import publish_capture

    latest = tmp_path / "latest"
    key = "win95/caption/gtk3/rest/minimize"
    first = tmp_path / "first"
    second = tmp_path / "second"
    reference = Image.new("RGB", (2, 1), "white")
    for run, dpi in ((first, 96), (second, 120)):
        directory = run / "visual" / key
        directory.mkdir(parents=True)
        compare(reference, reference, directory / "comparison.png", record_metrics=True, dpi=(dpi, dpi))
    publish_capture(second / "visual" / key, latest)
    publish_run(first, latest)
    assert collect([latest])[key]["referenceDpi"] == 120
