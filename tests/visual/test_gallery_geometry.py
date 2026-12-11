import pytest
from gallery.geometry import (
    device_bounds,
    device_overhang,
    fit_device_axis,
    fit_device_control,
    range_thumb,
    snap_child_span,
    whole_device_pixels,
)

SCALE = 1.25


@pytest.mark.parametrize(
    ("origin", "native_extent", "placement"),
    (
        (23, 105, (10.6, 84, 0)),
        (23, 104, (10.6, 84, 0.8)),
        (23, 103, (10.6, 83, 0.6)),
        (23, 102, (10.6, 82, 0.4)),
        (23, 101, (10.6, 81, 0.2)),
        (23.5, 105, (10.1, 84, 0)),
    ),
)
def test_a_native_span_starts_on_its_own_device_pixel_and_overhangs_by_the_rest_of_a_whole_extent(
    origin, native_extent, placement
):
    assert fit_device_axis(13, native_extent, origin, SCALE) == pytest.approx(placement)


def test_a_span_narrower_than_the_minimum_overhangs_by_the_difference():
    assert fit_device_axis(13, 105, 23, SCALE, minimum=90) == pytest.approx((10.6, 90, 6))


def test_a_native_control_is_fitted_on_both_axes():
    allocation, overhang = fit_device_control((13, 10, 103, 30), (23, 38), SCALE)

    assert (*allocation, *overhang) == pytest.approx((10.6, 8.4, 83, 24, 0.6, 0))


def test_the_painted_part_of_a_fitted_control_is_the_native_rectangle():
    (x, y, width, height), (right, bottom) = fit_device_control((13, 10, 103, 29), (23, 38), SCALE)

    assert device_bounds((x, y, width - right, height - bottom), SCALE, (23, 38)) == (13, 10, 103, 29)


@pytest.mark.parametrize(
    ("parent_layout", "parent_painted", "child_layout", "painted"),
    (
        ((0, 103.75), (0, 103), (3.75, 100), (4, 99)),
        ((0, 103.75), (0, 103), (26.875, 76.875), (27, 76)),
        ((0, 170), (0, 170), (148.75, 168.75), (149, 169)),
        ((0, 103.75), (0, 103), (82.5, 102.5), (82, 102)),
        ((0, 103.75), (0, 103), (0, 103.75), (0, 103)),
        ((10.25, 50.25), (10, 50), (12.75, 29), (12, 28)),
        ((0, 103.75), (0, 103), (4.75, 101), (5, 100)),
    ),
)
def test_a_child_span_keeps_whole_pixel_gaps_from_the_edge_a_narrow_child_is_nearest_to(
    parent_layout, parent_painted, child_layout, painted
):
    assert snap_child_span(parent_layout, parent_painted, child_layout) == painted


@pytest.mark.parametrize(
    ("track", "length", "fraction", "thumb"),
    (((20, 162), 28.4, 0.3125, (56, 84)), ((20, 110), 18, 0.3125, (43, 61)), ((9, 174), 13, 0.25, (47, 60))),
)
def test_a_thumb_part_way_along_its_track_fills_whole_device_pixels(track, length, fraction, thumb):
    assert range_thumb(track, length, fraction) == thumb


@pytest.mark.parametrize(("extent", "painted", "overhang"), ((479, 598, 0.6), (346, 432, 0.4), (480, 600, 0)))
def test_a_frame_paints_the_whole_device_pixels_of_its_extent_and_overhangs_by_the_rest(extent, painted, overhang):
    assert (whole_device_pixels(extent, SCALE), device_overhang(extent, SCALE)) == (painted, pytest.approx(overhang))


def test_a_frame_of_478_4_pixels_measured_in_single_precision_paints_598_device_pixels_without_overhang():
    measured = 478.3999938964844
    assert (whole_device_pixels(measured, SCALE), device_overhang(measured, SCALE)) == (598, 0)
