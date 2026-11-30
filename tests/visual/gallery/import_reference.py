"""Import a native VM's full-resolution screenshots and its Win32 geometry report."""

import argparse
import json
from pathlib import Path

from PIL import Image, ImageChops

HERE = Path(__file__).parent


def import_reference(layout_file, captures, output):
    views = "views" in captures
    page = "views" if views else "controls"
    layout = json.loads((HERE / f"{page}.json").read_text())
    header, *rows = layout_file.read_text().splitlines()
    dpi, left, top, right, bottom, cx, cy, width, height = map(int, header.split())
    controls = {}
    composition = None
    for row in rows:
        key, *rect = row.split()
        if key == "composition":
            composition = bool(int(rect[0]))
        else:
            controls[key] = [int(v) for v in rect]
    assert controls.keys() == layout["controls"].keys(), "Incomplete Win32 control inventory"
    assert all(w > 0 and h > 0 for _, _, w, h in controls.values())
    client = [cx - left, cy - top, width, height]
    frames = {}
    for state, path in captures.items():
        with Image.open(path) as screenshot:
            assert 0 <= left < right <= screenshot.width and 0 <= top < bottom <= screenshot.height
            if composition:
                assert screenshot.convert("RGB").getpixel((screenshot.width - 2, 2)) == (0, 0, 0), (
                    "Missing glass backdrop"
                )
            assert screenshot.convert("RGB").getpixel((cx + 2, cy + 2)) == (255, 0, 255), path
            frames[state] = screenshot.convert("RGB").crop((left, top, right, bottom))
    if views:
        # Win32 reports the first and last menu item; the bar continues to the client edges.
        _, y, _, h = controls["menu-bar/rest"]
        controls["menu-bar/rest"] = [0, y, width, h]
    else:
        caption = (0, 0, right - left, cy - top)
        assert ImageChops.difference(frames["active"], frames["inactive"]).crop(caption).getbbox(), (
            "Caption stayed active"
        )
        x, y, w, h = controls["entry/text"]
        x, y = x + client[0], y + client[1]
        entry = (x, y, x + w, y + h)
        assert ImageChops.difference(frames["active"], frames["interaction"]).crop(entry).getbbox(), "Selection missing"
    output.mkdir(parents=True, exist_ok=True)
    for state, image in frames.items():
        image.save(output / f"{state}.png")
    data = {"dpi": dpi, "client": client, "controls": controls}
    if composition is not None:
        data["composition_enabled"] = composition
    (output / ("views-geometry.json" if views else "geometry.json")).write_text(json.dumps(data, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("layout", "active", "inactive", "interaction", "views", "output"):
        parser.add_argument(f"--{name}", type=Path, required=name in ("layout", "output"))
    args = parser.parse_args()
    captures = {s: getattr(args, s) for s in ("active", "inactive", "interaction", "views") if getattr(args, s)}
    if set(captures) not in ({"views"}, {"active", "inactive", "interaction"}):
        parser.error("provide either --views or all of --active, --inactive and --interaction")
    import_reference(args.layout, captures, args.output)
