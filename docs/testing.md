# Testing

```
pip install --user -r requirements-dev.txt
python3 -m pytest tests
```

Control Panel → Passwords → Log On → **Test Luna startup flow…** rehearses boot,
user selection, wrong passwords, loading, desktop fade, switching users and logoff.
Use dummy passwords. **Hold loading screen** tests delayed readiness; **Continue**
releases it. **Run scenario** records a failed attempt followed by successful logins,
two user switches, logoff, another login and shutdown. **Shut down** and **Reboot**
rehearse the status-screen sequence without requesting a real power action. Choose an output folder for timestamped PNG frames,
`events.json`, and `flow.mp4` (requires ffmpeg). The desktop is a Spectacle snapshot;
the UI test uses the actual QML screens with simulated authentication and a preview fade.

For native startup integration and an automated recording, run:

```sh
python3 tests/record_login_flow.py --output /tmp/luna-flow-run
```

The destination must be new. The runner installs Luna in a disposable home and runs
an isolated KWin/Plasma session. It checks first-frame ordering, failed/successful
mock authentication, real KSplash startup, Plasma desktop/panel readiness, and the
actual KWin login fade, including an intermediate frame. Plasma supplies KSplash's
final desktop stage. Results are in `integration.json`, screenshots/logs, and
`recording/flow.mp4`; recording timestamps preserve capture delays. It does not change
the current desktop, authenticate accounts, or reboot. Dependencies are those of the
native desktop tests below, plus `ksplashqml` and ffmpeg.

**Booting Screen → Test boot sequence…** rehearses an optional text loader before
the graphical boot screen. The text-loader preview fills over 2.5 seconds by default;
this timing is adjustable in the QML and is not a measured boot duration. It does not
emulate firmware, run DOS, or alter the installed Plymouth sequence.

With the Windows 2000 login style, the installed post-login splash displays a
“Please wait” dialog. Its text follows actual KSplash session stages; it stays up
until the session completes instead of playing timed network/service messages.
The banner’s blue strip moves at the speed measured in the Windows 2000 guest.
Individual systemd unit reporting is not connected yet. The current banner variant
differs from the supplied video's; visual tests explicitly exclude that artwork.

For 1995, 1998, 2000 and 2001, **Distro Setup → Names and Logos → Shut Down**
has **Test shutdown…** and **Test logoff…** buttons. They use the unapplied preview
settings and always pass `--dry-run`: no session or power command runs. The classic dry run prints the requested command and exits. Action options and confirmation
buttons provide tooltips; combo-box help follows the selected action.

```sh
python3 tests/record_classic_power_flows.py --output /tmp/classic-power-review
```

This runs all supported action/cancellation paths with backend commands intercepted,
checks tooltip display and saves per-theme PNG captures and MP4 review reels. Reels
hold each capture for one second; they are not recordings of native animation timing.
The session app never announces that power is safe to cut: it cannot observe completion
after its own session ends. Real shutdown is handed to the system. Passing these
behavior tests does not establish original-OS shutdown-screen fidelity.

Video-reference visual regressions run with:

```sh
python3 -m pytest tests/luna/test_luna_video_flow.py tests/test_login_flow.py
python3 -m pytest tests/test_boot_visual_states.py tests/test_text_boot.py tests/test_loading_screen_reference.py
```

Boot checks cover empty/quarter/half/full loader bars at three resolutions, black
side margins, removal of the text overlay, uncompressed banner artwork and visible
status updates. Each comparison retains actual, expected and difference PNGs.

These compare welcome, logoff and shutdown renders against frames from the reference
video, check logo placement locally, and test fixed control dimensions at three
resolutions. Failed image comparisons retain actual, masked-reference and difference
PNGs in pytest's temporary directory. Text and account photos are explicitly masked
in full-frame comparisons because installed fonts and user pictures vary; separate
assertions check captions, alignment, avatar size and loading-state styling. Passing
these checks does not establish pixel-perfect font rendering or animation timing.

This is not a firmware/Plymouth/PAM integration test or proof of XP animation timing.
The native session uses the test account; account switching is simulated separately.
If these checks pass but installed startup still fails, reproduce it in a disposable
VM with a real boot and SDDM login before changing transition timings.

`tests/test_startmenu_reference.py` renders the Start menu at 1x and compares it with a
screenshot of the 1995 original:
size, bevel, separator, highlight, arrows and text positions must match; outside the icons and
the letter shapes, not a pixel may differ. The screenshots are in `tests/references` (sources in `SOURCES.md` there).

`tests/test_plasma_taskbar_reference.py`, `tests/test_plasma_window_reference.py` and `tests/test_plasma_desktop_reference.py` run the real
desktop: Setup installs into a throwaway home, then KWin and plasmashell run headless at 640x480 (800x600 for 2001 and Luna) with
each original's windows (Qt, GTK 3, GTK 4 and X11), Quick Launch entries and tray icons, and the
screenshot is compared with the original's taskbar and windows. They need KWin, plasmashell, spectacle,
Xwayland, xmessage and the MS W98 UI font, and are skipped without them; each look takes about 25 seconds.

`tests/luna/` tests the Luna components against the `xp*.png` references: the palette, the decoration, the
Plasma style and taskbar QML, the widget style, the Start menu, the Turn Off dialog, the log-on, splash and
Plymouth screens, and `test_flat_looks_unchanged.py`, which pins the flat looks' files byte for byte.

`python3 tests/render_report.py docs/compare [LOOK ...]` writes two images per look
(1995, 1998, 2000, 2001, luna):

- `showcase-<look>.jpg`: boot, login, a populated desktop preview, and seven taskbar variants, including overflow and chevron states.
- `showcase-controls-<look>.jpg`: controls grouped by type and labelled by toolkit and state.
  Each type has its own section with Qt, GTK3 and GTK4 examples together; scrollbars,
  sliders and progress bars have separate sections.
  Coverage includes buttons, checkboxes, radios, text and numeric fields, date/time editors,
  sliders, scrollbars, progress bars, tabs, lists, trees, tables, menus, toolbars, splitters,
  labels, window decorations and taskbars. Every look uses the same Qt catalogue in
  `controls_gallery.py`; GTK3 and GTK4 use `tests/gtk_showcase.py` in separate processes.

Scenes and controls render independently of reference screenshots. Missing reference files are
omitted. GTK rendering needs PyGObject, the corresponding GTK runtimes, KWin and D-Bus;
it runs in a disposable home and compositor session. Missing optional runtimes/assets are
reported on stdout, while rendering failures stop generation. Classic boot previews need the
upstream Chicago95 Plymouth assets (`CHICAGO95_SRC`, default `~/src/Chicago95`).
Qt Quick rendering requires the KDE KSvg and Kirigami QML modules.

Visual consistency checks:

- `python3 -m pytest tests/test_control_consistency.py -q` compares equivalent native,
  gallery and Control Panel controls for every OS look: buttons, checkboxes, radios,
  inputs, combos, spin boxes, sliders, and both scrollbar orientations. It checks
  normal, disabled, selected/mixed, hover, pressed and keyboard-focus states where
  applicable, including separate arrow and thumb states. Failures save expected,
  actual and difference PNGs in the test output directory.
- `python3 -m pytest tests/luna/test_luna_gtk_visual_consistency.py -q` renders GTK3/GTK4
  in isolated KWin sessions. It compares Luna checkbox pixels, radio interiors and
  dimensions, state changes, and Qt/GTK check marks. Checkbox comparisons are exact;
  radio interiors allow 2/255 channel rounding for antialiased hover glows. This is
  targeted cross-toolkit coverage, not a claim that every Qt/GTK widget is pixel-identical.
  It also compares classic and Luna tab borders with the first/second page selected
  and with disabled tabs, on all four sides. Fixed label boxes isolate borders from
  font rasterisation. Classic allows narrowly bounded bitmap-corner antialiasing,
  but rejects a border through the selected tab; Luna allows 2/255 corner antialiasing. The classic GTK4 override reuses
  the installed GTK3 notebook assets and is removed from the imports when switching to Luna.
  Qt and GTK previews use the same 11px interface font. GTK receives Qt's resolved font
  family so missing-font fallbacks also match; native font metadata verifies this.
  Progress bars are compared at 0%, 1%, 55% and 100%, disabled, reversed and RTL,
  horizontally and vertically. Checks require visible, increasing fill as well as
  matching pixels. Both classic GTK versions share the installed progress CSS;
  Luna explicitly sizes and segments the fill in both orientations.
  Group boxes compare a single border, fixed label space and child alignment in
  labelled, disabled and unlabelled cases. The showcase shows real labels and keeps
  group boxes in their own section, separate from switches.
  Dropdowns and spin boxes compare geometry, borders, arrow artwork and text placement
  in normal, disabled, hovered and pressed states. Smooth-font glyph antialiasing is
  excluded from the pixel comparison; glyph bounds and surrounding pixels are checked.
  Qt's Luna spin buttons also check for an uninterrupted surface between the arrows.
  Luna progress bars compare Qt/GTK3/GTK4 thickness, white inset and chunk pixels
  across fill levels, disabled, reversed and RTL states. Qt widget checks also
  require readable black labels and consistent sizing with or without text.
  Classic GTK controls and bitmap assets follow the active window/selection scheme;
  native palette checks cover Windows 2000 and XP Classic, including disabled inputs.
  Luna top-tab artwork is compared directly with Qt, including all three orange
  accent rows, inactive/hover gradients and the open selected-tab seam. GTK tab
  comparisons cover all four positions and selection, disabled and hover states.
  Luna GTK switches compare both positions across normal, disabled, hover, pressed
  and keyboard-focus states, including marks, thumb placement and visible feedback.
  Luna sliders use green-capped rectangular thumbs without marks and pointed
  thumbs facing a single row of tick marks, as in the XP screen-resolution control.
  Tests also require visible ticks, the pointed silhouette and a single grey track
  without a white highlight.
  Luna sliders compare Qt/GTK3/GTK4 thumb pixels in both orientations, including
  hover, pressed, disabled and endpoint states. They require a smooth gradient and
  compare GTK track geometry and thumb placement.
  Scrollbars compare bar/thumb geometry and end-arrow artwork, including disabled,
  hover and pressed thumbs. Luna grip checks independently require four dark ridges
  and four highlights, centred in horizontal and vertical thumbs, so two missing
  textures cannot pass just by matching each other. **GTK4 removed native stepper buttons:** its end arrows
  are decorative CSS artwork, not clickable controls, and cannot individually disable
  at the adjustment limits. GTK3 retains working steppers. The showcase labels this
  distinction; restoring functional GTK4 steppers requires application/toolkit changes.
- `tests/test_showcase.py` checks asset loading and taskbar geometry, including the
  narrower tray without a chevron and the 2001 login banner and boot logo.

Add `--details` to also generate `report-<look>-<part>.png` and `.txt` historical pixel
comparisons. Those diagnostic reports still require their reference screenshots and use the
original test scenes, masks and pixel differences.

## Folder-driven pixel parity

Run the exact Windows comparisons explicitly.

```sh
python3 -m pytest tests/visual/parity.py -q
python3 -m pytest tests/visual/parity.py -q -k "win95 and caption and gtk4"
python3 -m pytest tests/visual/parity.py -q -k "widget_gallery or window_frame_matches_windows"
python3 -m pytest tests/visual/parity.py -q -k "device_manager or start_menu"
python3 -m pytest tests/visual/parity.py -q -k properties
python3 -m pytest tests/visual/parity.py -q -k control_panel_hover
python3 -m pytest tests/visual/parity.py -q -k motion
python3 -m pytest tests/visual/parity.py -q -k "lock-screen or lock_screen or unlock_window"
```

In the review app, choose **All captures** and open a theme. **Widget controls** contains separate GTK 3, GTK 4, and Qt comparisons for individual controls and states. **Window frame** covers the active and inactive GTK header bars and KWin server decorations, including all four corners. **Widget gallery** shows the whole windows so you can inspect spacing and controls together. Each renderer uses its own measured bounds, so size differences appear in the editor. [Native fixture and reference capture instructions](../tests/references/SOURCES.md#native-widget-and-window-frame-gallery)

The suite discovers each theme's manifest under [tests/references/themes](../tests/references/themes).
The folder names are `win95`, `win98`, `win2k`, `winxp-classic`, `winxp`, and `win7`.
Every folder uses `caption-states.png`, `run.png`, `desktop.png`, `taskbar-band.png`, `device-manager.png`,
`start-menu.png`, `control-panel.png`, and `display-properties.png`.
The existing reference helpers resolve the old names for any captures moved into these folders.

Add `--basetemp=/tmp/chicago95-parity` to keep a run's images and pixel measurements together. Generate a
table by theme and component with `python3 tests/visual/report.py /tmp/chicago95-parity`. Pass additional
run directories with the latest reruns last. The report counts dimension mismatches and gives equal weight
to each same-size comparison when averaging its percentage of matching pixels. Pytest still reports
motion and coverage results.

Start the local tolerance editor and open the localhost URL printed by the server.

```sh
python3 tests/visual/tolerance_editor.py --serve
```

Each finished parity run publishes its newest comparisons to the local editor, including runs without
`--basetemp`. The editor keeps the latest images per checkout under `$XDG_CACHE_HOME/chicago95-visual`
(default `~/.cache/chicago95-visual`). To rebuild an empty cache and see images as they finish, run
`CHICAGO95_LIVE_CAPTURES=1 python3 -m pytest tests/visual/parity.py -q`. An open browser picks up
the results automatically after any in-progress edits are saved.
Pass capture directories before `--serve` to include older results.
**Failed only** hides passing comparisons regardless of review status. **All captures** also shows passes.
Size mismatches display both images at their recorded dimensions and have no paint or approval controls.
Reviews and annotations stay in the policy file.

Use the pencil to paint a tolerance on the Windows reference, current render, or difference image. The pencil
marks only differing pixels. A limit of 255 ignores them. The eraser restores exact matching, and the sidebar
shows the remaining differences.
The server saves each stroke to `tests/visual/tolerance-policy.json` and shows when it is saved. Use `--policy`
to edit a different file. In **Whole-image review**, select **Approve** and click **Approve current capture**
to save the displayed colors for that comparison. A regular parity run accepts either the Windows RGB value
or the approved RGB value at each reviewed pixel. A new RGB value or a size mismatch still fails. A changed
Windows reference requires a fresh approval. Saving Pending or Reject removes the approved colors.
Earlier approval labels need to be saved again to capture the approved colors.

Use **Rectangle** to set a tolerance on differing pixels inside a box. Use **Annotate** to click a pixel or
drag around an area and attach a note. Annotations save with the capture and leave its pixel comparison unchanged.

```sh
CHICAGO95_VISUAL_TOLERANCES=tests/visual/tolerance-policy.json python3 -m pytest tests/visual/parity.py -q
```

The command above also applies the painted limits. Set `CHICAGO95_VISUAL_TOLERANCES=""` for a fully exact run.

Check whether opaque vector fills overlap and whether the Suspend moon uses circular arcs.

```sh
python3 tests/icon_geometry.py overlap data/start-menu/suspend.svg --crescent-id moon
python3 tests/icon_geometry.py edge tests/references/themes/win95/start-menu.png ffffff --crop 39 212 48 216
python3 tests/icon_geometry.py crescent tests/references/themes/win95/start-menu.png ffff00 808000 --crop 34 208 58 232
```

The edge command fits one contiguous colour band per scanline. The crescent command estimates two circles
from the marked palette colours and reports the remaining pixel mismatches. Crops use left, top, right, bottom
coordinates. The overlap command samples each SVG shape independently at higher resolution to let shared edges
meet without treating antialiasing as an intersection.

| Component                 | Renders regenerated by the suite           | Current scope                                                                                                                                                                                                                                                                                                                                                                                                |
| ------------------------- | ------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Caption                   | Qt SVG, KWin, GTK 3, GTK 4                 | Rest, hover, held press, disabled Maximize and Close, and Restore.                                                                                                                                                                                                                                                                                                                                           |
| Run                       | Qt, installed Wayland on KWin              | One dialog per theme, plus empty and typed Windows 98 frames at 120 DPI. The history popup and its second selected row are compared on Windows 95, 98, 2000 and both XP looks. The live Windows 2000 check opens the installed popup with the mouse at 120 DPI. Separate checks cover the high-DPI Windows 98 default button bevel and the Aero dropdown arrow.                                              |
| Desktop                   | Plasma                                     | Idle desktop, open context menu and a hover band on every theme. The Windows 7 idle crop is the unobstructed top of the archived desktop.                                                                                                                                                                                                                                                                    |
| Taskbar                   | Plasma                                     | Unoccupied and populated bands on all six themes. Live height checks use the native DPI, and a single active button width is measured for the five older themes.                                                                                                                                                                                                                                             |
| Device Manager            | Qt                                         | Four-button action row on Windows 95 and 98. Console command chrome on Windows 2000, XP, and Windows 7.                                                                                                                                                                                                                                                                                                      |
| Start menu                | Qt                                         | Root menus, the Programs selection band and cascade edge on the classic looks, the selection bands and popup edges for All Programs and My Recent Documents in Luna, and the opaque search area, selected Back face and expanded Programs pane in Aero.                                                                                                                                                      |
| Boot                      | Qt, generated Plymouth artwork             | Full sampled frames on all six looks. Both compare 11 Windows 95 phases, 20 Windows 98 strip phases, six Windows 2000 strip phases and 45 Windows 7 animation phases. Windows 2000 also has a Qt playback cadence check.                                                                                                                                                                                     |
| Sign-in                   | Qt Quick                                   | Credential screens and sampled input states. The Windows 7 sign-in arrow has native 96 DPI captures for rest, hover, press, drag outside and release outside. The renderer verifies that the cancelled press sends no authentication request.                                                                                                                                                                |
| Post-login                | Qt Quick                                   | Windows 2000 compares the 120-DPI status window, bounds, dialog fill and banner-strip travel speed.                                                                                                                                                                                                                                                                                                          |
| Lock screen               | Qt Quick, installed Plasma greeter on KWin | Full frames for empty, typed, and rejected passwords on 95, 98, 2000 and XP Classic. The 9x references show the guest’s password-protected screen saver at 96 and 120 DPI respectively. XP Luna starts at its account tile. Aero compares 800×600 and 1024×768. A separate installed-greeter test checks the password field bounds or Luna’s idle tile and divider for every theme.                          |
| Radio controls            | GTK 3, GTK 4, Qt, SVG                      | Idle and selected indicators on all six looks at their captured DPI. XP Luna compares idle, hover and held press in both selection states across Qt and both GTK versions at 120 DPI. Windows 98, Windows 2000 and XP Classic also compare the installed SVG source at its native size.                                                                                                                      |
| File manager              | Thunar (GTK 3), GNOME Files (GTK 4)        | Navigation bands against Explorer on all six looks in GTK 3 and four looks in GTK 4. Win95 and Win98 GTK 4 coverage checks the Classic title strip across the sidebar seam. GTK 4 also checks the Luna Address field fill and Aero's address and Back/Forward states.                                                                                                                                        |
| Control Panel             | Qt                                         | Icon view from Windows 95 through XP and Category View on XP and Windows 7. XP tests compare all ten category icons, the page background, and the native link underline on hover and exit. Windows 7 compares the steady hover and opening at 96 DPI, the focused heading after a cancelled click, and three hover exits at 144 DPI. The rendered window requests the guest client size at the captured DPI. |
| Display Properties        | Qt                                         | Appearance on 95, 98, and 2000. Settings on both XP looks. Windows 7 Screen Resolution provides the native counterpart to the theme's Settings page. The renderer checks that the selected tab is visible and its page fits without scrollbars.                                                                                                                                                              |
| Window and caption motion | KWin, Qt Quick                             | All five older looks record a real minimize and taskbar restore. The Classic presets compare strip speed with the native measurements, and Luna checks that the strip travels while the window client retains its previous visibility. Aero compares live KWin window transitions and the Qt Quick caption face's hover and focus timing with the recorded Windows 7 frames.                                 |

### Capture DPI

Linux must render at the source screenshot's DPI, not at the host desktop's
current scaling. The reference manifest supplies component-specific scales;
widget-gallery geometry supplies its native DPI. Standard 96 DPI (100%),
120 DPI (125%) and 144 DPI (150%) may coexist within one theme. The nested
KWin capture harness sets the actual output scale and verifies it with
KScreen before the capture starts. Offscreen Qt renderers also verify the
device-pixel ratio and select fonts for that same scale. Captures that record
DPI expose both Windows and Linux DPI in their comparison metrics and editor.
A DPI mismatch is a capture error, not a visual tolerance. Never resize a
widget screenshot after rendering to make its dimensions agree.

The SVG renderer draws the actual artwork at the fixture dimensions. The KWin adapter opens a real window in a
nested session, drives the pointer and records the frame while the press is held. A second, fixed-size Qt window
uses an isolated KWin rule to disable Close. The suite checks that KWin reports both actions disabled, then uses the
settled frame bounds to compare the two expected button positions. The full disabled-state screenshot is saved as
`visual/<theme>/caption/kwin/disabled/screen.png` for inspecting missing buttons.
For caption results, use the test name to see what passed.

- `test_caption_matches_windows_pixels` compares a rendered face with the Windows capture. It requires the same dimensions and RGB values within the sampled region.
- `test_luna_svg_close_glyph_core_matches_windows_pixels` compares the solid interior of the Luna Close glyph in four states against the 24-bit XP capture.
- `test_kwin_disabled_caption_interior_matches_its_own_idle_state` compares two KWin renders. It checks that the disabled glyph and interior stay the same during hover, press, and click. Its images are saved under `visual/<theme>/caption/kwin/pointer-invariance/`.
- `test_caption_svg_stays_within_windows_rgb_budget` is a separate SVG regression test. By default, it permits a per-state mean RGB error. Run it with `--exact-originals` to also require zero RGB differences.

GTK 3 and GTK 4 render header-bar widgets with Setup's CSS and the specified state at the reference DPI.
The tests capture the painted caption faces and record the widget allocations separately.
Setup uses standalone SVG files for the classic, Luna and Aero caption faces. The GTK 4 fixtures take the buttons
from GTK's own `Gtk.WindowControls` after the compositor configures the window, check their state flags, and
include the native frame in the snapshot at its original size using the window's renderer.
The strict GTK caption comparisons use the compositor's screenshot. This includes display scaling
after GTK submits its buffer. A different solid marker for each state ties the on-screen frame to
the GTK widget coordinates used to crop each button and identifies captures of an earlier window.
The restored caption spacing checks measure the left edges of the painted buttons. They use Notepad
captures with the original inter-button gaps intact for the Classic and Luna themes, and the native
Windows 7 cluster widths for Aero. The fractional GTK 3 layout checks allow one physical pixel of
rounding per gap. The face comparisons still require exact dimensions and RGB values.
At fractional scales, caption crops use the authored face dimensions on the physical pixel grid.
The compositor's edge blending still appears in the pixel comparison.
At 120 DPI, GTK 4 loads the classic caption SVGs at their intrinsic 20×18 pixel size.
Setup keeps the CSS size at 16×14.4 logical pixels so the faces map to the output grid at 125%.
The restored GTK 4 caption nodes translate by a quarter device pixel on both axes;
maximized captions retain their separately calibrated position. This moves the whole
SVG-backed node instead of clipping a shifted background. Classic checkbox and radio
indicators use the same device-coordinate conversion. Labelled checkbox nodes have a
separate backing phase from standalone indicators; their caption spacing is adjusted
without changing the input target. Disabled radio faces retain the outer white bevel
relief in the shared vector artwork. Bevel ring widths and scrollbar
pattern tiles are authored in physical pixels so fractional scaling does not stretch
one-pixel strokes. The gallery measures control bounds again after KWin places the
window, using its actual surface origin rather than assuming a fixed pixel phase.
The native gallery explicitly uses the Win32 stock GUI font for its controls.
At 120 DPI Windows 98, 2000, XP Classic and XP Luna show identical stock
bitmap glyphs; the Linux gallery requests that imported strike without changing
the installed desktop or caption fonts. Full client and control comparisons
still require the original dimensions and pixel values.
For Luna at 120 DPI, Setup selects the larger SVG glyphs for both GTK and Aurorae. The live comparisons
pass the reference scale to Setup so the comparison uses the artwork that would be installed at that DPI.
The larger faces preserve the five-pixel edge regions from Luna's sizing margins, with shared vector paths
and gradients filling the corners, edges, and centre. The Luna 120-DPI checkbox variants use a shared
16-device-pixel SVG face, with three- or four-stop diagonal gradients, a solid frame and
two non-overlapping polygon arms for the tick. GTK 4 installs the 16px vector face; GTK 3
uses the same geometry on a 26px integer backing buffer with the appropriate
viewBox and placement. Qt caches the vector face at its native device size and
draws the shared tick without antialiasing. This keeps the native 16-pixel outline sharp without
shipping captured bitmap tiles. The Luna 120-DPI progress bar also uses native
eight-device-pixel segment spacing and a shared perpendicular green gradient.
GTK repeats a five-segment SVG tile spanning 32 logical pixels to avoid
fractional repeat drift. GTK 3 uses the same vector tile at its 64-pixel
backing density; Qt draws the same segments directly on the device
grid, rounding the growing edge to a segment boundary. GTK 4 additionally
corrects its inset shadow order and the full trough's subpixel tile phase;
partial progress retains its own phase. GTK progress allocation remains
continuous, unlike Win32's rounded-up segment count. The Luna 120-DPI
scrollbar uses a shared 21×23 stepper face, a three-stop trough ramp and
native chevron geometry. Qt computes the scroll thumb in device pixels;
GTK uses the same vector faces and separate grip geometry, with a separate
GTK3 backing density and GTK4 decorative end caps (GTK4 has no steppers).
The Luna 120-DPI push buttons share rounded SVG outlines and gradient stops
for normal, default, hot, pressed/toggled and disabled states. Qt sizes the
vector to the snapped device rectangle and centres the original stock-font
ink on that device grid. GTK uses independent corner and edge viewBoxes of the same vector at each
renderer's backing density, and the same centre gradient without changing
the button allocation. This avoids the additional border-image filtering. The leading edge uses a small
renderer-specific viewport phase, while the toggle-button variant retains
the unshifted geometry. GTK4 also aligns the toggled label by one native pixel. GTK4 draws the flat disabled outline directly to avoid texture
filtering on that edge.
At 125%, GTK 4 places the Luna faces 29 device pixels apart and raises the artwork by a quarter pixel to
reduce filtering along the horizontal edges. At 150%, GTK 4 loads the Aero faces at their native 144-DPI
pixel dimensions. Aero's 144-DPI progress bar uses a 27-device-pixel cross
section, with the same independently fitted horizontal and vertical gradient
stops in Qt and GTK. GTK's trough and fill occupy the full native height;
Qt paints the vector frame and variable-width determinate fill on the snapped
device rectangle. Horizontal end caps use separate fixed-width vector
shading gradients; GTK4 adjusts only the full fill inset to preserve the
empty trough. The animated native highlight on partial progress remains
a separate visual difference. Aero scrollbars use a scale-aware track and
vector direction glyphs at 144 DPI. GTK3 retains functional steppers; GTK4
reserves the end-cap regions for decorative arrows because its range no
longer exposes stepper widgets. Qt uses the same logical sub-control
geometry for painting, dragging and hit testing, including reversed ranges. The
interaction regression test clicks both arrows and the page region, then
drags the thumb in both orientations and all combinations of layout direction
and inverted appearance. The gallery rounds exact half-device-pixel boundaries
consistently even when KWin reports a repeating fractional surface origin.
GTK 3 uses an integer-density backing store at fractional DPI. At 120 DPI
a half backing pixel represents 0.3125 native artwork pixels. Setup aligns
the complete Classic checkbox geometry before rasterization; the GTK 4
and 96 DPI assets remain unchanged.
Etched separator strokes are calibrated to the integer backing grid at
120 and 144 DPI. At 120 DPI the GTK3 combo arrow uses a distinct 32×34
backing-density SVG with native bevel strokes rather than scaling the
96-DPI face. A whole ten-device-pixel scrollbar checker cell spans eight
logical pixels; the GTK3 and GTK4 backing assets share the vector tile
geometry while retaining their own intrinsic sizes, including a separate backing
phase for the disabled horizontal track. Qt and GTK share the checker cell
and arrow geometry; Qt also paints disabled ranges and held arrow buttons
directly on its physical grid, while GTK 4 aligns both checker axes for a
disabled horizontal range. Classic input arrows now share a geometric
triangle outline between Qt and GTK's SVG generator. The Classic 120-DPI trackbar also
shares the native disabled checker phase and solid tip seam. GTK 3 uses a
separate backing canvas for vertical thumbs; GTK 4 snaps the horizontal
thumb's vector face using the same phase for enabled and disabled controls.
The native cross-axis footprint reserves room for the horizontal snap and
aligns the vertical thumb with padding rather than translating it outside
the widget. At 120 DPI the Qt
combo and stacked spin controls paint the complete field and button bevels
on the device grid, while GTK uses renderer-specific arrow canvases. Qt entry wells paint
their two rings on the device grid; GTK entry text insets are calibrated
without resizing the control. Classic password masks share a look-specific
character helper (GTK 4 applications choose the character themselves).
Real compositor screenshots still include any filtering
that remains on the output grid; the comparison tolerances do not change.
GTK 4 uses output-pixel stroke widths for the Classic and modern etched
separators without changing their control allocation. At 120 DPI the whole
paint node is snapped to the corresponding Classic or Luna horizontal phase.
At 144 DPI the one-logical-pixel Aero slot paints two physical rows, with a
full trailing highlight. GTK 3 retains the native palette and allocation;
its fractional backing filter still affects the edges. The same device-grid rules
also apply to Qt controls and QML taskbar textures: Qt etched separators paint two physical rows, the shared Plasma
taskbar icon item aligns its origin and size to the output grid, and Aero
caption layers take the actual KWin client's scale instead of assuming
the screen attached to the decoration's offscreen render window.
The SVG generator regression tests also cover the standard 96 DPI vectors.
At fractional KWin scales, the Luna decoration snaps the SVG face to the physical pixel grid.
The capture accounts for KWin rounding the window origin separately from the face's position in the title bar.
An additional Aero Close check compares the normal and disabled GTK geometry and the available title pixels above
and below the painted face. Only the Windows reference test checks that the resulting pixel dimensions match
Windows, including partially painted edge pixels.
The Windows reference checks compare every unmasked RGB pixel and fail when the dimensions differ.
The known software-cursor mask is applied only to affected reference crops.

The desktop suite opens its menu in a nested Plasma session and takes a separate screenshot while hovering over
a command. It measures the right-hand gutter of the highlight independently of the command label. The full
menu comparison includes the menu's geometry and commands. The panel and button dimension checks sample
the painted geometry and allow for rounding at fractional output scales.

To check disabled KWin buttons against Windows specifically, run
`python3 -m pytest tests/visual/parity.py -q -k 'test_caption_matches_windows_pixels and kwin and disabled'`.
The Windows 7 disabled Close SVG also has three strict tests over measured dark, light and blue glass. Each uses the VM pixels at the button location with the controls hidden as its background.

Pytest stores the results under `visual/<theme>/<component>/<renderer>/` in its temporary output directory.
Pass `--basetemp <directory>` to choose that location.
The comparison image shows the original, regenerated image and amplified difference. If dimensions differ, the
test fails and saves both images at their original sizes, plus a top-left overlap diff for inspection.
The tests name the theme, renderer, state and control. KWin,
Plasma, Spectacle, the GTK GI runtimes and the normal Setup assets are required for live comparisons.

The coverage checks fail for references, components and renderers still missing from this suite. The existing
regression suites continue to cover more surfaces, including their motion and full application layouts. As new
components move into the common layout, add their references to each theme folder and register their rendering
scenarios once in the suite. A file alone cannot specify how to put a widget, desktop or session in the captured state.

Motion tests write the captured KWin video and measured results under `visual/<theme>/motion/`.
The timing assertions account for the sampling interval. Full frame-by-frame pixel comparisons for these transitions
remain open.

The Device Manager renderer uses a fixed device inventory and draws at the captured guest DPI. The Start menu
references keep their original rows. A missing menu entry can produce a dimension mismatch even when the common
rows line up. For example, the Windows 95 capture contains Suspend and the Windows 98 capture contains Windows
Update and Favorites.

For larger Windows 7 reference scenes, Guest Additions 7.2.4 delivered a 1920×1440 native framebuffer when
VBoxSDL used a 1920×1440 virtual host display with fullscreen resizing. The Run client still measured
568×291 at 144 DPI on both the 1280×960 and 1920×1440 desktops. Use separate fixtures for captures at a
different guest DPI. [VirtualBox video mode hints](https://docs.oracle.com/en/virtualization/virtualbox/7.2/user/vboxmanage.html)
