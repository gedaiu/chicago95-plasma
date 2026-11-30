"""Generate the Win32 fixture's C layout from the same component list as GTK and Qt."""

import json
import sys
from pathlib import Path

page = sys.argv[1] if len(sys.argv) > 1 else "controls"
assert page in ("controls", "views")
layout = json.loads(Path(__file__).with_name(f"{page}.json").read_text())
print(f"#define VIEWS_PAGE {int(page == 'views')}")
width, height = layout["client"]
print(f"#define CLIENT_WIDTH {width}\n#define CLIENT_HEIGHT {height}")
print("static const struct Control {const char *kind, *state; int x,y,w,h;} controls[] = {")
for name, rect in layout["controls"].items():
    kind, state = name.split("/")
    print(f'    {{"{kind}", "{state}", {", ".join(map(str, rect))}}},')
print("};")
