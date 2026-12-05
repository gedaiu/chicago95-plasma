import chicago95ui
import pytest


@pytest.mark.parametrize(
    "installed_styles, family",
    [
        (["Regular", "Bold", "Italic", "Bold Italic"], "Arial"),
        (["Regular"], "Liberation Sans"),
        ([], "Liberation Sans"),
    ],
)
def test_banner_lettering_is_arial_only_where_its_bold_face_is_installed(installed_styles, family):
    assert chicago95ui.banner_family(installed_styles) == family
