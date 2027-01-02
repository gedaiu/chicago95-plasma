# Reference screenshots

Screenshots of the original 1995, 1998 and 2000 desktops that the pixel tests compare our renders
with. All are from Nathan's Toasty Technology page, http://toastytech.com/guis/ (thanks!).

| File | Source |
| --- | --- |
| `win2000-boot-bar.png` | Windows 2000 Professional English OEM CD, native 640×480 boot screen. Nine of eighteen blocks filled, cropped at (273, 436), 165×10. |

System Properties, from other pages:

| File | Source |
| --- | --- |
| `win98-se-shutdown-dialog.png` | Installed English Windows 98 SE guest, 640×480 VGA. Alt+F4 from the desktop opened the shutdown dialog. |
| `win98-se-shutdown-vm.png` | Same guest, shutdown wordmark captured at 640×400, 0.877 seconds after confirming. Box-filtered to 160×120 to compare with the 4:3 Plymouth composition. |
| `win98-se-shutdown-preview.png` | Windows 98 Second Edition CD, installed LOGOW.SYS (320×400 indexed bitmap), corrected to 4:3 and box-filtered to 160×120 for the composition test. |

Desktop icons, Run, and the taskbar's menu:

The packaged Windows 2000 desktop icons use the original resource masks and the
15-bit ImageList palette visible in the guest's RGB565 desktop capture. The
resource IDs are recorded in `data/desktop-icons/native/sources.tsv`.

The 120 DPI XP Classic Start flag uses the first 20 columns of the 25 × 20
32-bit bitmap 143 in the English XP SP3 `explorer.exe`. The five trailing
columns are transparent. For the stock XP Classic face, the 20 × 20 dithered
flag comes from the independently captured XP Classic VM Run desktop at 120 DPI
(`xp-classic/run-120dpi.png`, x=4, y=999). Custom palettes use the transparent
Explorer resource. The Start menu's original banner and shortcut icon
resources are listed in `data/start-menu/native/sources.tsv`.

`setup/tahoma-bold-taskbar-strikes.json` records the 16 glyphs where the XP
SP3 guest’s 14 px Tahoma Bold differs from FreeType. A native GDI program
selected `CreateFontA(-14, ..., FW_BOLD, ..., NONANTIALIASED_QUALITY, ..., "Tahoma")`
and read the metrics and bitmap rows using `GetGlyphOutlineW(GGO_BITMAP)`. The
font builder applies the measurements only when the imported font tables match.
The Windows 2000 entry in that file (the bold `S`) is read from the Start
caption in `themes/win2k/taskbar/start-button/idle.png`, where the 2000 Tahoma
Bold differs from FreeType. `setup/tahoma-menu-strikes.json` holds the regular
`g` read from the XP Classic menu in `themes/winxp-classic/desktop/context-menu.png`;
the same capture shows GDI keeping the design bearings of `v` and `y`. The
Windows 2000 Start flag `logo-flag-2000-20-rgb565.png` is the 20 × 20 block at
x=4, y=4 of that Start button capture, with the button face made transparent.

| File | Source |
| --- | --- |

Windows XP (Luna and XP Classic), from Toasty Technology, GUIdebook, Wikipedia and a project-owner capture:

| File | Source |
| --- | --- |
| `xp-sp3-device-manager-bands.png` | Windows XP Professional SP3 English, GRTMPVOL_EN. First 74 client rows of Device Manager at (75, 72), 800×600 desktop, default theme and font size. |
| `xp-sp3-boot-bar.png` | English Windows XP Professional SP3 x86 volume CD (GRTMPVOL_EN), captured in an offline KVM guest at native 640×480. Eighteen consecutive states of the fully illuminated loading bar, cropped at (255, 351), 126×15 each. Matching states repeated about 1.69 seconds apart. |
| `win95-osr2-120dpi-run-icon.png`, `win98-se-120dpi-run-icon.png` | Installed Cirrus drivers at 120 DPI and 256 colours. Capture coordinates (22, 580) at 1024×768 on 95 and (22, 836) at 1280×1024 on 98 SE, both 32×32. |
| `themes/win98/run/120dpi-empty.png`, `120dpi-typed.png` | Local Windows 98 SE guest, Cirrus driver at 1280×1024, 120 DPI and 256 colours. Windows+R opened Run. Both captures crop (5, 787)–(465, 987) at framebuffer size. Backspace cleared the field, then typing `notepad` enabled OK. The command was left unexecuted. The capture has a solid navy active caption. |
| `win2000-pro-120dpi-run-icon.png`, `xp-sp3-120dpi-run-icon.png` | 1280×1024, 120 DPI, RGB565. Windows 2000 Run hourglass at (20, 816), 32×32. XP Luna Run at (17, 814), 40×40. |
| `themes/win2k/shutdown.png` | Windows 2000 at 1024×768, 96 DPI, 24-bit colour. Shut Down from the Start menu by keyboard. Dialog at (303, 166), 417×269. |
| `xp-sp3-classic-120dpi-run-icon.png` | Windows Classic on a separate XP SP3 disk, 1280×1024 at 120 DPI. Run icon at (19, 816), 40×40. |
| `win7-sp1-144dpi-radio-normal.png`, `win7-sp1-144dpi-radio-checked.png` | Windows 7 Display control panel at 150%, 1280×960. Smaller and Larger radio faces at (423, 261) and (423, 399), 19×19 each. |
| `themes/win7/motion/caption-close-144dpi.png` and `.txt` | 144-DPI Notepad, 1280×960. Three 90-frame trials at 60 Hz of the 13×16 left interior of the close button at (638, 80). Pointer entered at frame 12 and left at 48. Timestamps are elapsed milliseconds. |
| `win7-sp1-144dpi-restore.png` | Same 144-DPI Aero guest, maximized Notepad. Restore button at (1163, 0), 40×29. |
| `win7-sp1-mmc-commands.png` | Six 16×16 RGBA cells read from the installed Windows 7 Professional SP1 x86 VM. In order, Back, Forward, Console Tree, Help and Action Pane are zero-based cells 0, 1, 10, 15 and 17 of System32/mmc.exe RT_BITMAP 202. Scan is cell 0 of System32/devmgr.dll RT_BITMAP 358. The four commands visible in their enabled state in the Aero screenshot composite over its clear toolbar to within one level per RGB channel. |
| `win7-sp1-144dpi-caption.png` | Windows 7 SP1 WDDM, 1280×960 at 150% after logging back in. Active restored Notepad button cluster at (545, 75), 160×30. Captured directly from the VirtualBox framebuffer. |
| `win7-sp1-144dpi-caption-mattes.png` | VirtualBox WDDM Aero guest at 1280×960 and 144 DPI. Native active Notepad stays at the same position in all three framebuffer screenshots. A temporary full-screen WinForms window behind it cycles through `#181818`, `#E8E8E8` and `#446688`. The three 30-row bands start with the solid backdrop sample in column 0 and the adjacent glass at original x=800 in column 1. Columns 2–161 contain the unscaled button group from (836, 181). |
| `themes/win7/caption/disabled-close-mattes.png` | Windows 7 SP1 Aero at 144 DPI on a 1280×960 VirtualBox framebuffer. A WinForms window with disabled Maximize and Close sits over full-screen dark, light and blue backgrounds (`#181818`, `#E8E8E8`, `#446688`). Each 30-row band contains two 75×30 crops from (916, 181). The first crop shows glass with the caption controls hidden via the form’s ControlBox property. The second crop shows the disabled Close button. |
| `win2000-pro-run.png`, `win2000-pro-taskbar-band.png` | Installed Windows 2000 Professional, Cirrus Logic 5446 driver. Empty Run dialog at 1024×768, 96 DPI, 24-bit colour with the stock 18-pixel caption: (5, 556), 347×179. Taskbar at 1280×1024, 16-bit colour: (535, 996), 8×28. |
| `xp-sp3-classic-run.png`, `xp-sp3-classic-taskbar-band.png`, `xp-sp3-classic-device-manager-bands.png` | XP Professional SP3 with Windows Classic applied in a separate guest overlay at 800×600. Run at (5, 389), 347×179. Empty taskbar band and the first 74 Device Manager client rows at (75, 66). |
| `win95-osr2-run.png`, `win98-se-run.png` | English OSR2 and SE reference guests, 640×480 VGA. Empty Run dialog at (5, 285), 347×163. |
| `win95-osr2-start.png`, `win98-se-start.png` | Root menus opened with Ctrl+Esc on the same guests. OSR2 at (2, 185), 164×271. SE at (2, 114), 177×342. |
| `win95-osr2-taskbar-band.png`, `win98-se-taskbar-band.png` | Unoccupied section of the respective 256-color panels at (535, 452), 8×28. |
| `themes/win95/desktop/hover-band-96dpi.png` | Windows 95 OSR2 QEMU desktop at 640×480 and 96 DPI. The 1×17 column at (413, 243) includes the entire highlight on the first desktop menu item. The desktop menu was opened with a right-click and the first item selected with Down so the pointer stayed clear of the column. |
| `themes/{win95,win98}/taskbar/truecolor-band.png` | The same QEMU guests with True Color (24 bit) selected in the Display Settings, at 640×480. Windows 95 uses 96 DPI, cropped at (400, 452), 8×28. Windows 98 uses 120 DPI, cropped at (400, 447), 8×33. Row zero is RGB (223, 223, 223) in true color and RGB (192, 192, 192) in the 256-color captures. |
| `themes/{win95,win98,win2k,winxp-classic,winxp}/taskbar/start-button/{idle,held-outside,released-outside,dismissed}.png` | Direct QEMU framebuffer crops with the pointer clear of the button. Press Start, move away while holding the button, release there, and click outside to dismiss the menu. Each manifest records the crop coordinates and scale. Windows 95 OSR2 and 98 SE use 640×480 at 96 and 120 DPI respectively. XP Luna uses 1280×1024 at 120 DPI with an RGB565 display. Windows 2000 Professional and XP Classic use 1024×768 at 96 DPI in 24-bit colour, with the stock caption, menu and small-caption metrics restored and the 2000 taskbar re-snapped to its one-row 28 pixels. XP's open Start menu casts its drop shadow on the top five rows of the two held XP Classic crops. The full frames of those captures give the shadow model in `bin/chicago95-startmenu` (black at 8-bit alphas 113, 84, 43, 14 and 3 from the menu outwards, starting five pixels after the menu's left and top edges) and the menu's place in both guests: two pixels from the screen's left edge, its last row directly above the Start button, four rows over the taskbar. The XP Classic taskbar with Notepad and Calculator open gives the task buttons' columns in `tests/test_taskbar_reference.py` (Start button 2 to 53, first task button from 59, 160 pixels wide, 3 apart). `plasmoids/org.chicago95.start/contents/images/logo-xp-16-classic-face.png` is the 16×16 block at x=2, y=3 of the XP Classic idle crop, with the button face made transparent. |
| `win98-se-device-actions.png`, `win98-se-appearance.png` | English SE guest. System Properties action row at (28, 365), 353×23. Display Properties Appearance sample at (47, 60), 355×193. |
| `win98-se-display-monitor.png` | Display Properties Background tab, complete monitor and stand at (132, 60), 184×169. |
| `win98-se-mouse-right.png`, `win98-se-mouse-left.png`, `win98-se-jack-closed.png`, `win98-se-jack-open.png` | English SE Mouse Properties. Both handedness states at (204, 128), 83×80. Double-click test box at (343, 328), 25×17 closed, and (337, 305), 31×40 open. |
| `win98-se-boot-strips.png`, `win98-se-boot-strips.txt` | English SE cold boot on an emulated Pentium II. Sixteen samples of the bottom seven VGA rows at 640×400. The text file records host timestamps and relative phases. |
| `w2k-setup-back.png` | Windows 2000 Professional graphical Setup Back button at (323, 396), 75×23. |
| `xp-sp3-start-menu.png`, `xp-sp3-taskbar-band.png` | English XP SP3 guest, 800×600 Luna desktop. Root menu at (0, 93), 380×477. Empty taskbar at (398, 570), 8×30. |
| `win95-osr2-device-actions.png` | Windows 95 OSR2 System Properties, Device Manager tab. Four-button action row at (28, 365), 353×23. |
| `win95-osr2-display-radios.png` | Windows 95 OSR2 English, 640×480 Standard VGA desktop. Off and on radio buttons from Display Properties, Background tab, cropped at (357, 370) and (410, 370), each 12×12. |
| `xprun.png` | https://guidebookgallery.org/pics/gui/system/features/run/winxppro.png (GUIdebook, Marcin Wichary, https://guidebookgallery.org/screenshots/winxppro: Windows XP, the Run dialog) |

Additional shell audit references (2026-11-12):

| File | Source |
| --- | --- |
| `themes/win95/sign-in.png` | https://www.guidebookgallery.org/pics/gui/startupshutdown/login/win95.png (640×480, Windows 95 Welcome to Windows dialog) |
| `themes/win98/sign-in.png` | https://www.guidebookgallery.org/pics/gui/startupshutdown/login/win98.png (640×480, Windows 98 Welcome to Windows dialog) |
| `themes/win98/sign-in/640x480-typed.png` | Local Windows 98 SE guest (2026-12-26), 640×480, 96 DPI, user profiles on. Full frame of Welcome to Windows with `ref` and one password character typed, caret off. |

The shipped `sddm/Chicago95Plasma/key-9x.png` is the isolated 45×48 key icon at
(115, 122) in `themes/win95/sign-in.png`, with the face colour made transparent.
`splash/chicago95.splashscreen/contents/splash/images/windows98.png` is the Windows 98
boot artwork corrected from 640×400 to 640×480 with nearest-neighbour sampling.
The Plymouth build draws the moving strip from the same SVG palette fields as Qt.
Fresh native reference captures cover every palette state.

### Native boot frames

Each directory under `themes/` has a `boot.png` captured from the guest's
QEMU framebuffer. Windows 95 OSR2 and Windows 98 SE were both captured
at 640×400. The tests stretch those references to the VGA display aspect
of 640×480 with nearest-neighbour sampling. The refreshed 98 artwork keeps
the original cloud and wordmark shapes and maps its colours to the guest
palette. Its moving strip is compared at phase 18 of the theme's 20 phases.

Windows 2000 Professional was captured at 640×480 with six of eighteen
progress blocks filled. XP SP3 was captured at 640×480 at phase 9, established
by an exact match with the XP boot-bar strip listed above. Both XP desktop
themes use this frame. The native-size stock preview uses the installed
XP SP3 `WINDOWS/System32/ntoskrnl.exe` bitmap resource 1 and the measured
VGA palette. The stock Plymouth installer copies that same backdrop.
The loading bar is drawn from the animated SVG parts.
The scalable wordmark remains in use for larger previews and custom
branding. Windows 7 SP1 was captured at 1024×768 with the logo
fully visible at phase 82. The full-frame comparison uses the layout
and lettering for that resolution.

The fresh Windows 98 SE guest provided all twenty phases in
`themes/win98/boot/strip-phases.png`. Each entry is a 640×7 crop from
(0, 393). The test stretches from the original 640×400 framebuffer
before cropping the rendered 640×480 bounds. The vector strip uses
twenty palette fields and two repeating dither patterns. The colors
rotate through the fields while the edge patterns stay in place.

The fresh Windows 2000 Professional guest provided phases 1, 2, 3, 8,
79, and 159 in `themes/win2k/boot/strip-phases.png`. Each entry is a
640×10 crop from (0, 416). The timestamp file records a complete cycle,
including the initial 391 ms hold and the wrap back to phase zero.
The moving strip advances four device pixels per phase.

The Windows 7 SP1 guest supplied consecutive boot phases 3 through 47
at 1024×768. `themes/win7/boot/animation-frames.png` packs the 200×200
crops from (412, 284) in rows of eight. The timestamp file records
host time from the first capture of phase 3. The median observed
interval is 71 ms. The desktop session followed phase 47 on this run.
The two native lettering crops use the same guest at phase 20.

The Windows 95 artwork comes from the installed guest's indexed `logo.sys`
bitmap. The bundled PNG retains those indices and uses the VM palette
from the first full-frame reference. The GIF cycles entries 236–255.
Eleven additional `themes/win95/boot/phase-*.png` framebuffer captures
verify that this palette cycle reproduces the native movement, including
the changes above the bottom strip. The boot GIF alternates 50 ms and
60 ms frame intervals to express the measured cadence in GIF units.

`themes/win7/sign-in.png` is the 800×600 QEMU framebuffer on Windows 7
SP1 before credential entry. The strict test excludes the account-picture
interior, including the cursor there. The 4:3 background in the theme
at 1280×960 is IMAGE resource 5032 in the installed guest's `Windows/System32/imageres.dll`.
The 1024×768 lock-screen reference uses IMAGE resource 5033 from the same file.
The Control Panel category icons (`runtime/data/control-panel/native/win7/`) are icon groups 86, 88, 120, 144, 161, 195,
196 and 197 of that file, imported by `tools/import-windows-7-icons.py`. The 72-pixel frames are not in the file.
The 32-pixel taskbar icons (`themes/aero/icons/taskbar/32/`) come from the same guest through the same tool: icon groups
27 (Control Panel) and 1023 (Explorer) of `imageres.dll`, 102 of `wmploc.DLL` and 32528 of `iexplore.exe`.
The Run dialog's 32-pixel icon (`runtime/data/run/native/aero/run-32px.png`) is group 160 of its `shell32.dll`.
The Start orb at 100% (`themes/aero/widgets/start-button/windows7-orb.png`) is bitmap 6801 of the guest's `explorer.exe`. The
check boxes and radio buttons at 100% (`themes/aero/widgets/controls/indicators/`) are images 508 and 517 of its
`aero.msstyles`. The same tool imports both. Other scales use the drawings.
The taskbar button of an open window at 100% (`themes/aero/widgets/task-button/windows7-task-button.png`) is image 1014 of the
same `aero.msstyles`, in its ten states. The welcome screen's busy ring (`themes/win7/session/busy-ring.png`) is bitmap 5002
of the guest's `imageres.dll`, identical to the strip Setup downloads.
Buttons, text fields, drop-down lists, sliders, scroll bars, progress bars and tree expanders at 100%
(`themes/aero/widgets/controls/originals/`) come from the same `aero.msstyles`; `CONTROL_IMAGES` in the tool lists each
image's number. The window buttons at 100% (`themes/aero/widgets/titlebar/originals/`) and the corners of
the window frame are cells of that file's `STREAM` 971, put together by `tools/import-windows-7-icons.py captions`. Spin boxes, tabs, headers and group boxes are drawings at every scale.
The same guest at 800×600 produced `themes/win7/sign-in/rejected-800x600.png`
after one incorrect password submission. The comparison masks the software cursor.
Return dismisses the confirmation and restores the credential form.
The 1280×960 sign-in and rejection frames come from the same Windows 7 SP1
installation running under VirtualBox with Guest Additions. The sign-in
surface uses 96-DPI controls at that resolution. The four `sign-in/power-menu-*.png`
crops are from the 800×600 QEMU guest at (619, 458) through (765, 537).
They show the initial menu and the three keyboard highlights entered
with Down. Hibernate was available and Sleep was unavailable in this guest.

The Windows 2000 Professional and XP SP3 sign-in PNGs in the corresponding
theme folders are 1280×1024 QEMU framebuffers at 120 DPI after sign-out.
The XP Classic guest uses the Ctrl+Alt+Delete alternate logon dialog.
The XP Luna guest shows its single local account on the Welcome screen.
The comparisons exclude the software cursor and Luna's account picture.

### Radio controls

The per-theme `widget-controls/radio-*.png` files isolate idle and selected
radio indicators. The Windows 95 pair are the 12 × 12 crops at (3, 28) and (3, 7)
of `win95/shutdown/radio-states.png`, captured in true colour. The 16-colour
`win95-osr2-display-radios.png` shows the same pixels with the light rim (223) as 192.
Windows 7 uses `win7-sp1-144dpi-radio-normal.png` and
`win7-sp1-144dpi-radio-checked.png` at 144 DPI. The other four
references are 1280×1024 QEMU framebuffer captures at 120 DPI.

| Theme | Native dialog | Idle bounds | Selected bounds |
| --- | --- | --- | --- |
| Windows 98 SE | Shut Down Windows | (506, 449, 518, 461) | (506, 425, 518, 437) |
| Windows 2000 Professional | Location Information | (374, 340, 386, 352) | (238, 340, 250, 352) |
| XP Classic | Folder Options, Tasks | (287, 309, 301, 323) | (287, 287, 301, 301) |
| XP Luna | Folder Options, Browse folders | (124, 252, 140, 268) | (124, 230, 140, 246) |

The Windows 2000 and XP tests quantize the renders to the RGB565 guest palette.
XP Luna also captures hover and held press on both Browse folders choices.
These four crops use the same bounds at 120 DPI. The pointer was over the
adjacent label and releases occurred outside the control to preserve selection.

| File | Source |
| --- | --- |

`data/xp-logon-banner.png` is only the 411×93 banner at (71, 131) in that capture.
It validates the XP banner, not the Classic window frame or the Linux session controls.

`data/2000-logon-banner.png` is the 411×93 banner at (306, 192) of
`themes/win2k/sign-in/1024x768.png`, the Windows 2000 Professional guest's Log On dialog after logging off, at
96 DPI and 1024×768 in 24-bit colour with the pointer parked at (900, 699). The stock Windows 2000 boot image is bitmap resource 1 in
`WINNT/System32/ntoskrnl.exe` from the installed professional guest.
Its sixteen palette entries are rendered as measured on the QEMU VGA display.
`themes/win2k/boot/phase-00.png` records the first frame with an empty
loading bar. Progress and custom labels remain live.

Luna shutdown/logoff button state strips in `luna/lib/images/xp-turn-off-buttons.bmp`
and `xp-log-off-buttons.bmp` are unchanged copies of `src/res/to_buttons.bmp` and
`src/res/su_buttons.bmp` from [ClassicShutdown](https://github.com/aubymori/ClassicShutdown/tree/dfd9ae79d16fb8f2684e83e4f99e5effe5305562)
(GPL-3.0; commit `dfd9ae79d16fb8f2684e83e4f99e5effe5305562`). At 100% scale the Turn Off and Log Off
dialogs draw the strips themselves; at other scales the icons are antialiased vectors and continuous gradients at the
display resolution.
Its `src/FriendlyDialog.cpp` documents the normal/pressed/hot frame mapping,
with keyboard focus using the hot frame and disabled Stand By using frame 9.

Luna's title bar buttons, window frame and controls at 100% scale are drawn from the bitmaps of `luna.msstyles`, as
extracted by [QuickXP](https://github.com/freitagdavid/QuickXP) (`themes/luna`). `tools/import-windows-xp-luna.py`
writes them to `themes/luna/widgets/titlebar/originals` (`captions` and `frames`) and
`themes/luna/widgets/controls/originals` (`controls`). Every other scale keeps the drawn shapes.

More of Luna's pictures at 100% scale come from the same importer, out of the XP SP3 guest's own files:

| Picture | Source |
|---|---|
| Start button | `BLUE_STARTBUTTON_BMP.png` of `luna.msstyles`; its 33 rows lose row 16 and the last two |
| Start button's flag | `explorer.exe` bitmap 143 |
| Taskbar's window buttons | `BLUE_TASKBANDBUTTON_BMP.png`; its 28 rows stretched to the taskbar's 30 |
| Start menu's panels and lines | `BLUE_STARTUSERPANEL`, `BLUE_STARTPANEL…BACKGROUND` and `BLUE_START…SEPARATOR` |
| Frame around the Start menu's user picture | `BLUE_USERTILEBACKGROUND_BMP.png`; its 55 pixels stretched to 62 |
| Start menu's green arrow, at rest and lit | `BLUE_STARTPANELMOREPROGARROW_BMP.png` and `BLUE_STARTPANELMOREPROGARROWHOT_BMP.png` |
| Start menu's Help icon | `shell32.dll` icon 24, in its four sizes |
| Band behind Control Panel's and Device Manager's menu and tools | `BLUE_TOOLBARBACKGROUND_BMP.png` |
| Lit, held and switched-on tool buttons in Control Panel and Device Manager | `BLUE_TOOLBARBUTTONS`, and `BLUE_TOOLBARBUTTONSSPLIT` with `BLUE_TOOLBARBUTTONSSPLITDROPDOWN` for a button with its own arrow; `NORMALBLUE.ini` holds their fixed edges |
| Task pane's headers and arrows | `shellstyle.dll` (`Resources/Themes/Luna/Shell/NormalColor`) bitmaps 110, 112 and 100 to 107 |
| Picture behind Control Panel's categories | `shellstyle.dll` bitmap 26 |
| Control Panel's corner flag, in XP Classic too | `shell32.dll` bitmap 240, first 22×22 |
| Turn Off dialog's blue face | `msgina.dll` bitmap 20142 |
| Welcome screen's Turn Off picture | `logonui.exe` bitmap 107 |
| Turn Off dialog's flag | `msgina.dll` bitmap 20143 |
| Shut-down buttons | `msgina.dll` bitmap 20150, the strip already kept as `xp-turn-off-buttons.bmp` |
| Display Properties' monitor, in XP Classic too | `themeui.dll` bitmap 126 |

The Desktop page's list icons (`shell32.dll` group 200, `shimgvw.dll` groups 2 and 4) and the Themes page's Recycle Bin
(`shell32.dll` group 33) are shared with XP Classic and drawn at every scale.

### Boot and shut-down sequences

`themes/<theme>/sequence/` holds one QEMU framebuffer capture per screen each guest shows from power-on to its desktop
and from Shut Down to power-off, recorded on 2026-12-21 by sampling the framebuffer five times a second while the
guest booted, was signed in where it asks, and was shut down from its own dialog. `sequence.json` lists the stages in
order with the recording's elapsed milliseconds and the parity cases that compare ours with them. Windows 95 OSR2 and
98 SE: 640×480. Windows 2000 Professional and XP Classic: the 96-DPI overlays at 1024×768. XP Luna: the SP3 guest at
1280×1024 and 120 DPI. Windows 7 SP1: QEMU std VGA at 800×600 (Basic, no glass; none of these stages show a window
frame). The 95 guest powers off through APM, so its recording ends in black without the closing screens. The 95, 98
and 2000 guests blacken every desktop pixel whose column and row add up to an odd number behind the Shut Down dialog;
XP Classic and XP Luna fade the desktop to grey there.

Boot flow videos supplied by the user:
- https://www.youtube.com/watch?v=SQC1Wb-susU — MiSTer/ao486 Windows 95. Firmware/FreeDOS menu at 2–4s is platform-specific; bitmap at 6–26s, black at 28s, plain desktop 30–36s, shell at 38s, shutdown dialog at 44s. No password prompt in this recording.
- https://www.youtube.com/watch?v=iG61OiM1tzA — Windows 98 password-bypass demonstration. Bitmap around 5s, login around 10s. Subsequent help/mail/file-dialog detour is not the normal startup sequence.
- https://www.youtube.com/watch?v=GOZcfOFQK-s — Windows 2000 from 8:40. `w2k-video-text-loader-523.png` is the unchanged 1280×720 frame at 8:43. `w2k-video-startup-dialog-544.png` is at 9:04. Text loader precedes graphical boot; status dialog says “Preparing network connections...” then “Applying your personal settings...”. Firmware branding and video capture artifacts are not OS UI. The dialog's banner differs from the currently bundled login-banner variant; tests explicitly mask that artwork and text while comparing frame/body.

Windows 7 (Aero), from Toasty Technology (http://toastytech.com/guis/win7.html): lossless 1024x768 true-colour
captures at 96 DPI over the plain blue background, so the glass tint is measured without a wallpaper behind it.

| File | Source |
| --- | --- |
| `win7screenres.png` | http://toastytech.com/guis/win7screenres.png (Screen Resolution: the active glass frame and caption buttons at 1:1, an Explorer address bar, buttons and drop-downs, a context menu, the superbar with the orb, pinned and active tasks, the tray and two-line clock) |
| `win7dragedge.png` | http://toastytech.com/guis/win7dragedge.png (Notepad in the active glass frame with its red Close button, menu bar and scroll bar, beside the Aero Snap preview and its glass streaks) |

The Windows 7 exact-pixel audit also uses these original-size captures.

| File | Original |
| --- | --- |

The `file-manager/navigation.png` images in the Windows 95 OSR2, 98 SE,
2000 Professional and both XP SP3 theme folders are native 120-DPI QEMU
captures of My Computer opened with Windows+E. Each crop starts at the
Explorer client and includes its original navigation band. Windows 95
shows the menu and pane headers with the toolbar hidden. Windows 7 uses
the 96-DPI navigation strip at `(7, 31)–(527, 63)` from `win7explorer1.png`.

`themes/win7/file-manager/menu-visible.png` is the idle menu bar of a maximized
Computer window in the local Windows 7 Professional VM at 800×600 and 96 DPI.
Explorer's **Always show menus** setting was enabled in a temporary copy of the
guest. The native framebuffer crop is (0, 57)–(207, 78).

`themes/win95/file-manager/navigation-toolbar.png` is the Windows 95 OSR2
Explorer client from the local QEMU guest at 800×600, 120 DPI and 256
colors. The crop at `(58, 82)–(578, 133)` shows the menu and toolbar with
View > Toolbar enabled. GTK 3 uses this capture for its toolbar comparison.

The `run/history-open.png` and `run/history-down.png` files are unscaled
guest framebuffer crops of the Run history list after Alt+Down and after
one Down press. The history consisted of commands already used in the
reference guests. No command was executed during capture. The crop
(left, top, right, bottom) is (62, 248, 337, 367) for Windows 95 and
Windows 98 (both 640 × 480 and 96 DPI), (62, 519, 337, 638) for
Windows 2000, (62, 429, 337, 639) for XP Classic, and (69, 657, 389, 867)
for XP Luna. Windows 2000 and XP Classic were at 1024 × 768, 96 DPI and
24-bit colour, with `notepad` run once beforehand so the first two rows are
short. XP Luna was at 120 DPI with 16-bit colour.

The XP Luna `run/120dpi-*.png` states came from the local SP3 guest at
1280×1024 and 120 DPI in RGB565. Win+R opened Run, and the capture records
the cleared field, `notepad` entered without submitting it, and Tab focus on
OK and Cancel. The held frame captures Cancel while Space is down. Releasing
Space dismisses the dialog. Each file uses the same client crop
(6, 793)–(403, 983), outside the caption and borders.

The four Classic `file-manager/caption-seam.png` crops use the same 120-DPI
Explorer captures. Each 8×8 sample is from a clear part of the active title
strip. The top-left coordinates are (298, 60) for Windows 95, (380, 141) for
Windows 98 and Windows 2000, and (407, 168) for XP Classic.

The per-theme desktop and populated taskbar samples for Windows 95 OSR2,
98 SE, 2000 Professional and both XP SP3 looks were captured from the local
QEMU reference guests at 120 DPI. Windows 95 used 1024×768. The other
four guests used 1280×1024. The desktop frame ends immediately above the
taskbar. The populated taskbar sample contains the left 420 pixels after
opening a single active Untitled - Notepad window. A desktop right-click
supplies the popup crop. Its hover sample is a one-pixel column from the
highlighted row's right gutter.
Windows 98 uses the second native capture set with the plain teal desktop.
The first set showed the guest's alternate navy desktop wallpaper.

The Windows 98 Quick Launch artwork in `data/taskbar-icons/win98/16` comes
from the guest's 16×16 four-bit RT_ICON resources. Show Desktop is
`SHELL32.DLL` group 35, resource 293. Internet Explorer is `IEXPLORE.EXE`
group 32528, resource 4. Outlook Express is `MSIMN.EXE` group 2, resource 3.
The 20×20 Notepad icon and Start flag were captured independently at 640×480
after restarting the guest at 120 DPI in 256 colors. The Notepad task button
and caption provided white and navy backgrounds for recovering transparency.
The flag uses the Start button's silver face as its transparent color.
The pixel tests compare the installed Plasma panel to the 1280×1024 capture.

The Windows 2000 and XP Classic small taskbar icons come from their local
installer resources. Windows 2000 Show Desktop, Internet Explorer and
Outlook Express use 16×16 frames from SHELL32.DLL (group 35, resource 316),
IEXPLORE.EXE (32528, 5) and MSIMN.EXE (2, 4). Notepad uses the 16×16
NOTEPAD.EXE group 2 frame, resource 8 on 2000 and 6 on XP. The shell samples
that frame at the center of each destination pixel to draw the 20×20 icon.
The Quick Launch images and XP Notepad use the shell image list’s 5-bit
color channels. The Windows 2000 Notepad frame retains its source palette.

The Windows 7 desktop reference uses the unoccupied top 220 rows of the
1024×768 SP1 Aero Start capture. Its populated taskbar is the 420×40 crop at
(0, 728) of the Windows 7 SP1 guest under VirtualBox with Aero glass on (DXVK on a software rasteriser), at 1024×768
and 96 DPI, the desktop set to the plain colour 67 149 209, Screen Resolution open and the desktop focused. The
guest's `ColorizationGlassReflectionIntensity` was 4 and is set to Windows' default 50 for the capture, which then
equals the `win7screenres.png` crop pixel for pixel. The desktop popup `desktop/context-menu.png`
is the 167×229 crop at (341, 256) of the Windows 7 Professional SP1 x86 QEMU
guest at 1024×768 and 96 DPI, standard VGA adapter, with the desktop set to
the plain colour 67 149 209. A right-click at (341, 256) opened the menu and
three Up presses selected Screen resolution, the pointer parked at (700, 500).
`desktop/hover-band.png` is the 1×22 column at (147, 159) of that crop.

`data/wallpapers/Bliss.png` is a lossless PNG conversion of
`WINDOWS/Web/Wallpaper/Bliss.bmp` from the XP SP3 guest. The Windows 7
wallpaper retains the installed guest's `Windows/Web/Wallpaper/Windows/img0.jpg`
bytes. Setup stretches Bliss and scales the Windows 7 image to cover the display.

Two JPEG figures supply layout references for application dialogs. Their compression excludes them from RGB comparisons.



`win7-sp1-basic-device-manager.png` and `win7-sp1-basic-category.png` are
lossless, full-screen captures from a clean, offline Windows 7 Professional
SP1 x86 installation from the owner's English DVD. Captured at 800 × 600
and the default 96 DPI with the standard VGA adapter. Use their client areas
for MMC alignment and Category View layout. The title bars show Windows 7 Basic.

`themes/win7/control-panel/hover.png` is the unscaled 328 × 80 crop at (70, 127)
from the same guest, with the pointer over System and Security. It includes
the selection outline and fill from top to bottom.

The other SP1 captures use the same installation with the VirtualBox WDDM
display driver and Windows Aero enabled. DwmIsCompositionEnabled returned true.
The desktop was 1024 × 768 at 96 DPI unless stated otherwise. All crops below
are lossless and retain the guest pixel grid.

| File | Captured surface |
| --- | --- |
| `win7-sp1-aero-category.png`, `win7-sp1-aero-device-manager.png`, `win7-sp1-aero-start.png` | Full desktop with the named window or menu open |
| `win7-sp1-aero-category-detail.png` | The Appearance and Personalization category body at (9, 65), 781 × 483. The pointer was moved outside the window. |
| `win7-sp1-aero-taskbar-properties.png` | 398 × 423 Taskbar and Start Menu Properties client, and one row of the frame below it |
| `themes/win7/lock-screen/1024x768.png`, `themes/win7/lock-screen/800x600.png` | Locked session with its credential field, at 1024 × 768 and 800 × 600 |
| `themes/win7/sign-in/password-{typed,selected,cleared}.png` | Windows 7 Professional SP1 x86 QEMU guest with the standard VGA adapter at 800 × 600 and 96 DPI. Unscaled crops at (280, 402) measuring 271 × 43. The sequence types four sample characters, selects them with Ctrl+A, and clears them with Backspace. |
| `win7-sp1-aero-calendar.png` | Calendar client at (672, 465), 336 × 247 |
| [Screen Resolution](../../docs/compare/win7-sp1-screen-resolution.png) | Native display settings opened with `control desk.cpl` |
| `themes/win7/control-panel/hover-opening.png` | Five consecutive 8 × 8 samples at (362, 163) over the System and Security card, from its last idle frame through its first four highlighted frames |
| `themes/win7/control-panel/hover-exit.png` | Three 60 Hz trials at 144 DPI on a 1280 × 960 desktop. Each row contains five consecutive 12 × 12 samples from (611, 224), beginning with the final highlighted frame. The pointer moved from (235, 210) to (155, 183). The frame sampled 33 ms after the host move still showed the highlight. The 50 ms frame showed the idle fill in all three trials. The timing is from those trials; the highlighted faces were replaced by the 96-DPI face of `control-panel/hover.png` on 2026-12-26. |
| `themes/win7/control-panel/category-press.png` | Six 8 × 8 samples at (362, 163) from the Windows 7 SP1 reference VM at 800 × 600 and 96 DPI. Samples show idle, hover, left press on System and Security, pointer outside while held, pointer over the heading again while held, and release outside. The crop stays clear of the pointer and labels. |
| `themes/win7/control-panel/hover-outline.png` | System and Security card at (78, 135), 320 × 80, with the pointer over the heading in the same 96-DPI VM session. The test compares the two outer rows and columns on each edge to cover the complete border. |
| `themes/win7/control-panel/category-focus.png` | System and Security heading at (130, 135), 165 × 24, in the same capture sequence after release outside. The pointer stays outside the crop and the heading remains focused. |
| `win7-sp1-start-opening.png` | Five consecutive 10 × 10 samples at desktop (206, 550), beginning with the last frame before the Start program pane appears |
| `win7-sp1-start-orb-hover.png` | Twenty-five consecutive 7 × 12 samples at desktop (7, 740), left of the logo, beginning when the pointer moved onto the orb |

The motion samples came from the presented virtual display at 60 Hz. The Start
opening was checked with both keyboard and mouse. The tests measure change
between displayed frames. Input latency and individual GPU refresh timing are
outside these comparisons.

The five 96-DPI `themes/win7/motion/caption-*.png` sheets record Notepad's minimize, maximize,
restore and close button hover transitions and a separate change of window focus.
Each has three successive trials of 120 frames, ten frames per row, in reading
order. Each frame is an unscaled 25-pixel-high crop. The accompanying text file
contains monotonic timestamps in milliseconds, one row per trial. Pointer entry
was requested at frame 15 and exit at frame 70. For focus, the desktop and then
the title were clicked at those frame indices. Restore was captured with Notepad
maximized. The upper-left desktop coordinates for minimize, maximize, close,
focus and restore are (758, 99), (787, 99), (813, 99), (813, 99) and (946, 0).

The two `themes/win7/motion/window-*.png` sheets use the same trial layout and
timestamps for whole-window transitions. A click on Notepad's Maximize or
Minimize button starts each transition. A click on Restore or the taskbar button
returns it to its original bounds. Each tile summarizes the 1024 × 768 desktop
at 32 × 24 pixels for measuring the displayed change across the workspace.

The Classic `themes/*/motion/title-strip.json` files preserve the measured vertical
speeds from the Notepad minimize and taskbar restore captures listed in the [legacy audit](../../docs/legacy-windows-visual-audit.md).
Their sampling allowances are the existing live KWin regression limits. The XP Luna
`themes/winxp/motion/{minimize,restore}.png` sheets show the same actions in Notepad.
Each sheet contains fourteen copies of the 1280 × 1024 QEMU framebuffer reduced to
160 × 128, read left to right and top to bottom. The timestamps record screenshot
midpoints relative to the click release and the duration of each screenshot call.
The sparse capture distinguishes the moving strip from the stationary window client.

The Windows 95 OSR2 and Windows 98 SE `lock-screen/` folders contain 640 × 480
QEMU framebuffer captures of the password-protected screen saver. The three
frames show the empty password box, three entered characters, and the “Passwords”
message after submitting them. Windows 95 used 96 DPI and Windows 98 used 120 DPI.
Each manifest gives the rectangle containing the guest pointer.

The Windows 2000 Professional `themes/win2k/lock-screen/` frames came from the
local QEMU guest at 1280 × 1024, 120 DPI and RGB565. Ctrl+Alt+Delete and **Lock
Computer** opened the unlock prompt. The next two frames show three sample
characters entered and the result of submitting them. The pointer is at the
top-left corner, outside every dialog. The strict frame comparison masks that
pointer area, and a separate check measures the window bounds.

The Windows XP SP3 Classic `themes/winxp-classic/lock-screen/` frames came from
`chicago95-winxp-classic-audit` at 1280 × 1024, 120 DPI and RGB565. The User
Accounts control panel was set to classic logon. Win+L opened Unlock Computer.
The next frames show three sample characters entered and the modal rejection
after submitting them. The pointer was moved to the top-left before capture.

The Luna `themes/winxp/lock-screen/1280x1024.png` frame came from the local
SP3 guest at 120 DPI in RGB565. Win+L opened the Welcome screen with the
signed-in `ref` account. That guest account has no password, so the frame
shows the account tile before unlocking. The comparison supplies its
original 48 × 48 Chess portrait from the XP installation disc’s `I386/CHESS.BM_`
to the renderer as account data. The stock wordmark is LOGONUI bitmap 123.
The Windows 7 Professional wordmark is bitmap 120 from the guest's
`Windows/Branding/Basebrd/basebrd.dll`.

The Windows 2000 and XP Classic unlock banners use MSGINA bitmap resources
101 and 103. The message font corrections in `setup/tahoma-message-strikes.json`
come from calling `GetGlyphOutlineW(GGO_BITMAP)` on 14-pixel Tahoma in both
reference guests with an identity transform. Each entry records the black-box
width, horizontal bearing, ascent, advance and monochrome rows. Setup matches
the installed font’s outline and hinting tables before using those strikes.

The Windows 2000 `themes/win2k/post-login/1280x1024.png` frame follows automatic
logon in the same guest. It shows “Loading your personal settings...” before the
desktop appears. The status dialog occupies (363, 288)–(917, 447).
`post-login/strip-travel.png` contains two 548 × 5 crops of the banner’s moving
strip, taken at (366, 387) before logon while the same status window says
“Windows is starting up...”. The samples are 1,098 ms apart. Their highlight
moves 175 framebuffer pixels while the window and strip geometry stay fixed.

The Windows 7 shutdown measurements used the same offline SP1 WDDM guest.
`themes/win7/shutdown/status-800x600.png` is an unscaled full frame from the
Windows 7 Professional SP1 reference VM at 800×600 and 96 DPI. The capture was
taken about 0.9 seconds after an ACPI power-off request on the sign-in screen.
The Plymouth comparison excludes the spinner area because its phase varies
between runs.

`win7-sp1-shutdown-1024.png` and `win7-sp1-shutdown-800.png` are unscaled
240 × 68 crops of “Shutting down...” from 1024 × 768 and 800 × 600 displays.
Their upper-left corners are (392, 304) and (280, 220), respectively.
The native spinner's changing pixels span a 20 × 20 square at (409, 324)
and (297, 240). The 1024 × 768 time series sampled the presented guest at
30 Hz from the final Start menu click. The 800 × 600 capture contributes
geometry only. At 1280 × 960 and 144 DPI, `win7-sp1-shutdown-144dpi.png` is a native 360 × 102 crop. The spinner spans 30 × 30 pixels at desktop (487, 390). Its poses repeated after 0.833–0.867 seconds in the presented-frame capture. [Shutdown timings and method](../../docs/windows-7-pixel-audit.md#shutdown-from-the-desktop-to-power-off)

## Desktop shutdown choosers

The six `themes/*/shutdown.png` fixtures are unscaled crops of the default Alt+F4
chooser from the desktop. The upper-left corners are in framebuffer pixels.

| Theme | Framebuffer and DPI | Crop | Guest state |
| --- | --- | --- | --- |
| Windows 95 OSR2 | 1024×768, 120 DPI | (282, 261), 460×246 | Single-user radio chooser |
| Windows 95 OSR2 (`shutdown-96dpi.png`) | 1024×768, 96 DPI | (338, 283), 347×201 | Same chooser, pointer outside the crop |
| Windows 98 SE | 640×480, 96 DPI | (158, 100), 323×173 | Radio chooser without Stand by |
| Windows 98 SE (`shutdown-120dpi.png`) | 1280×1024, 120 DPI | (426, 341), 428×212 | Same chooser, pointer outside the crop |
| Windows 2000 Professional | 1024×768, 96 DPI, 24-bit | (303, 166), 417×269 | Dropdown with Shut down selected, opened from the Start menu by keyboard |
| Windows 2000 Professional (`shutdown-120dpi.png`) | 1280×1024, 120 DPI | (397, 237), 486×313 | Same chooser, RGB565, pointer outside the crop |
| XP SP3 Classic | 1280×1024, 120 DPI | (397, 246), 486×285 | Classic dropdown with the Welcome screen disabled |
| XP SP3 Classic (`shutdown-96dpi.png`) | 1024×768, 96 DPI, 24-bit | (303, 173), 417×247 | Same dropdown, opened from the Start menu by keyboard, pointer outside the crop |
| XP SP3 Luna | 1280×1024, 120 DPI | (432, 260), 418×246 | Welcome-screen power chooser |
| XP SP3 Luna (`shutdown-96dpi.png`) | 1280×1024, 96 DPI | (484, 275), 314×200 | Same chooser, pointer outside the crop |
| Windows 7 SP1 | 800×600, 96 DPI | (171, 143), 458×223 | Basic desktop, client area only |

The strict Qt comparison masks the captured pointers in Windows 98, XP Classic
and Windows 7. It quantizes the rendered output to RGB565 for the guests
that presented that format. The other reference pixels and the crop dimensions
are compared exactly. The Windows 98 comparisons use the guest's solid blue title
bar setting. The other Windows 98 theme colours stay in effect.

The `themes/win2k/shutdown/dropdown-{log-off,shutdown,restart,standby}.png`
files are 260×54 crops at (372, 320) of the Windows 2000 Professional guest's
1024×768, 96-DPI, 24-bit framebuffer. The XP Professional SP3 guest's
Classic chooser uses 260×67 crops at (372, 327) with the same display mode
and an additional Hibernate row. Alt+Down opens each picker. Home and
successive Down presses highlight each action without executing it.

The `themes/{win95,win98}/shutdown/transition-wait.png` files are unscaled
640×400 framebuffer captures. Both QEMU guests started from a 640×480
true-color desktop. The script timestamped each newly presented image after
pressing Enter in the shutdown chooser. The Windows 95 wait graphic first
appeared in the 993 ms sample, followed by black at 1008 ms. Windows 98
first showed its wait graphic at 1106 ms and black at 1632 ms. These are
host sample times from a single run per guest.
The Windows 95 image is compared at the native framebuffer size. The
Windows 98 capture is corrected to 640×480 with nearest-neighbour scaling
to match the display aspect ratio used by Setup's generated artwork.
The lower sky uses the bottom 35 display rows of the shutdown capture.
The same area of the boot artwork supplies the clouds behind the caption.
`setup/windows98-shutdown-sky.png` contains the text-free photograph.
The caption uses a separate SVG.

`themes/winxp/shutdown/button-states.png` contains 44×42 crops from the
120-DPI XP SP3 Luna guest. The rows are Stand By, Turn Off and Restart.
The columns are idle, hovered and held down. Each active state was captured
twice with the pointer in different positions. The sheet joins the unobstructed
regions at their original coordinates and uses no resampling. The Stand By
hover sample equals idle. Each held press was released outside its button.

`themes/winxp/shutdown/cancel-states.png` uses an 84 × 29 crop at desktop
(754, 465) from the same chooser. The columns show the idle, hovered and held
Cancel button. For hover and hold, two pointer locations supply unobstructed
parts of the tile. The press was released outside the button.

`themes/winxp/shutdown/keyboard-focus-*.png` records the initial Stand By focus
and the next three Tab stops on the same XP SP3 guest at 1280×1024, 120 DPI and
RGB565. The three power icon crops are 44×42 at (504, 358), (618, 358) and
(732, 358). Cancel uses the same crop as the pointer-state comparison. The
pointer stayed outside the chooser and no power action was invoked.

`themes/win95/shutdown/button-states.png` uses 80×25 crops from the 96-DPI
Windows 95 guest. Rows show Yes, No and Help. Columns show idle, hover and held
press. The active-state crops use the same two-pointer-position method. All
three hover tiles equal idle. The held states show the solid inset outline.

`themes/win98/shutdown/button-states.png` uses 106×31 crops from the 120-DPI
Windows 98 SE guest. The rows are OK, Cancel and Help. The columns are idle,
hover and held press. Each hover was captured before any button press.
The held tiles were assembled from two pointer positions and released outside
the button. The three hover tiles match idle.

`themes/win98/shutdown/radio-states.png` uses unscaled 260×84 crops at
(500, 414) from the same Windows 98 SE guest. The rows show the initial Shut
down choice, Restart after pressing Down once, and Restart in MS-DOS mode
after pressing Down twice. The pointer was outside the crop.

The Windows 2000 Professional state files are unscaled 24-bit captures from the
guest at 1024×768 and 96 DPI. `themes/win2k/shutdown/dropdown.png` is the 260×54
popup at (372, 320) after Alt+Down. `choices.png` stacks four 274×69 crops, 65
pixels right of and 128 below the dialog's corner.
Home selects Log off ref, then Down selects Shut down, Restart and Stand by.
`button-states.png` uses 77×25 tiles, with rows for OK, Cancel and Help, and
columns for idle, hover and held press. Hover equals idle. Each hover was
captured before pressing its button, and each press was released outside.

XP Classic uses the SP3 guest at the same display mode with the Welcome screen
disabled. `themes/winxp-classic/shutdown/dropdown.png` is the 260×67 list at
(372, 327) after Alt+Down. `choices.png` stacks five 274×69 crops at the same
offset from the dialog's corner.
Home selects Log off ref. Down advances through Shut down, Restart, Stand by
and Hibernate. The pointer is outside the crops.
`themes/winxp-classic/shutdown/button-states.png` uses the same 77×25 tiles
as the Windows 2000 state sheet, and the entire sheet matches that capture.

Both guests reached 96 DPI from their 120-DPI setting, which left a 19-pixel
caption metric. The state sheets were taken in that state and hold client pixels
only. Before the two full-dialog captures, `CaptionHeight` was set back to the
stock -270 and the session restarted. The computer picture in both dialogs is
MSGINA icon group 22 at (23, 110): `themes/luna/screens/shutdown/artwork/nt-shutdown-computer.png`
is that 32×32 16-colour image from the Windows 2000 guest's `msgina.dll`, identical in XP.

Windows 7 uses the same 800×600 Basic desktop as its primary chooser
reference. `themes/win7/shutdown/dropdown.png` is the 317×67 list at (237, 269),
with the shadow outside the list excluded. `choices.png` stacks five 336×68
crops at (234, 245). Home selects Switch user, then Down advances through
Log off, Restart, Hibernate and Shut down. The guest did not offer Sleep.

`themes/win7/shutdown/button-states.png` uses 75×23 crops of OK, Cancel and
Help from the 96-DPI Basic desktop. Columns show idle, settled hover and held
press. Paired captures after the fade completed use two cursor positions to
keep the crop unobstructed. Each held press was released outside the button.
`button-hover-timing.json` records three separate Cancel-button enter and leave
trials, sampled at screen pixel (470, 345) from QEMU screenshots. Times are
milliseconds from input dispatch to the end of each capture.

## Caption interaction states

The six `themes/*/caption-states.png` fixtures are native framebuffer crops of Notepad
on the Windows 95 OSR2, Windows 98 SE, Windows 2000 Professional, XP SP3 Classic,
XP SP3 Luna and Windows 7 SP1 Aero reference VMs. The look names in the filenames
are `win95`, `win98`, `win2k`, `winxp-classic`, `winxp` and `win7`. The Aero capture
was taken at 144 DPI.

The classic and XP sheets were recaptured at 96 DPI on 2026-12-21 from QEMU framebuffers:
Windows 95 OSR2 and 98 SE at 640 × 480, Windows 2000, XP Classic and XP Luna at 1024 × 768
in true colour. A Win32 probe replaced Notepad: one
`WS_OVERLAPPEDWINDOW` window at (100, 100), 300 × 120, and the disabled window described
below at (100, 260). The classic faces are 16 × 14 at (344, 106), (360, 106) and (378, 106);
the Luna faces are 21 × 21 at (327, 106), (350, 106) and (373, 106). The disabled faces sit
one pixel right and 159 rows lower. The maximized Restore face ends 20 pixels before the
screen's right edge on the classic guests and 25 before it on Luna, from row 2. For hover and
press the pointer's hot spot rests two pixels inside the lower-right corner of the button's
hit area, outside the face. Each `caption/cluster.png` is the resting capture from five
pixels before Minimize to two after Close (three and three on Luna).

The XP Luna sheet uses 24-bit colour at 1024 × 768 on the Windows XP Professional SP3 guest.
The three restored Notepad faces start at (704, 41), (733, 41), and (762, 41).
The disabled Maximize and Close faces start at (539, 155) and (568, 155) in the Win32 probe.
The maximized Notepad Restore face starts at (966, 2). All faces are 27 × 27 framebuffer pixels.

Each sheet has six bands for rest, hover, held press, disabled, Restore, and
the result of releasing a held button after dragging the pointer away. The
first column contains adjacent title background pixels. The remaining columns
contain Minimize, Maximize and Close in order, with inter-button gaps removed.
For hover and press each face comes from a separate trial on that button. The
test excludes the lower-right cursor region on the legacy QEMU guests. The
Restore slot comes from clicking Maximize on Notepad. Aero clips the first row
of that button at the top of the screen.

The disabled band includes Maximize and Close from a separate native Win32
window. Its style includes `WS_MINIMIZEBOX`, and leaves out
`WS_MAXIMIZEBOX`. Its system menu greys `SC_CLOSE` via `EnableMenuItem`.
All PNGs preserve the unscaled guest pixels from their selected areas.

The four Classic themes also have a `caption/cluster.png` crop of the restored
Notepad title bar with its inter-button gaps intact. These are direct libvirt
framebuffer captures. The 96-DPI Windows 95 OSR2 crop is `(463, 50, 520, 64)`.
The 120-DPI crops are `(432, 33, 504, 52)` for Windows 98 SE,
`(1019, 141, 1090, 159)` for Windows 2000 Professional and
`(1046, 168, 1117, 186)` for XP SP3 Classic. The left bevel highlights start
16 and 18 pixels apart at 96 DPI, and 21 and 23 pixels apart at 120 DPI.

The Luna cluster is the restored XP SP3 Notepad frame from the same capture
procedure. The 120-DPI crop at `(1026, 216, 1119, 243)` preserves the original
29-pixel pitch from Minimize to Maximize and from Maximize to Close.

The theme manifests map several earlier fixture basenames to the canonical
`run.png` and `taskbar-band.png` files. The alias retains the capture provenance
listed above. The Windows 7 folder adds two native-sized crops. The 144-DPI
Run client is the unscaled 568 × 291 area at (22, 598) of the 1280 × 960 SP1 Aero
VirtualBox framebuffer, with `regedit` typed into the field. The 96-DPI taskbar
band is the unoccupied 8 × 40 region at (535, 728) in `win7screenres.png`.

The manifests also keep aliases for the previously captured `device-manager.png` and
`start-menu.png` fixtures. The Windows 7 Device Manager file is a 782 × 46 crop from (80, 72)
of `win7-sp1-aero-device-manager.png`. The test uses its first 778 columns,
which end before the glass frame. The empty toolbar band at (175, 23)
extends to (776, 46), past the last command and inside the right border.
`win7/device-manager/tree-frame.png` uses
the 778 × 518 client at the same origin. Tests sample the gutter, sunken
tree edges, unobstructed viewport, and the expanded and collapsed branch
glyphs at their native positions. `tree-branch-hover.png` contains three
13 × 11 crops from Windows 7 SP1 Aero at 800 × 600 and 96 DPI. The order
is the expanded root with the pointer over its branch (20, 89), the
collapsed Computer branch under the pointer (40, 107), and Computer
opened with the mouse button still held (40, 107). The pointer was within
the branch cell below the crop for each frame.
`win7/device-manager/console-tree-states.png` contains seven 27 × 23
frames cropped at (64, 53) from the 800 × 600 VM at 96 DPI. The toolbar
starts at (14, 53) on that desktop. The frames show idle, hover, press,
held outside, released outside, checked and restored. The cursor
rectangles are masked in hover and press. The command-band reference
also supplies the six 16 × 16 toolbar icon crops beginning at row 27
and columns 4, 27, 58, 89, 112 and 143 within the client.
`win7/device-manager/scan-unselected.png` and `scan-states.png` use
the 27 × 23 crop at (149, 53) on the 800 × 600 VM at 96 DPI.
The first records the toolbar on launch before selecting a device.
The second records idle, hover, pressed, held outside and released
outside with the computer selected. The scan icon in the older
command-band reference also uses the selected-computer context.
`win7/device-manager/scan-progress.png` is the 282 × 88 dialog crop
at (13, 30) from the 800 × 600 VM at 96 DPI during an active scan.
The dialog comparison masks the exposed desktop at its upper corners.
The Windows 2000 Device Manager band
uses the VM's RGB565 color depth for the comparison.
The `win2k` manifest also samples the unobstructed 370 × 25 band from
(260, 0) within that capture. The five 16 × 16 toolbar icon comparisons
use (126, 4), (149, 4), (181, 4), (203, 4), and (234, 4) within the
same capture, in the order Back, Forward, Up one level, Console Tree,
and Help. The 16 × 16 XP Help comparisons use (90, 27) in the Luna
command band and (90, 28) in XP Classic at 96 DPI.
The Windows 2000 `device-manager/console-tree-states.png`
contains seven 27 × 25 tiles from (200, 30) on the 1280 × 1024 RGB565
desktop at 120 DPI. The sequence is idle, hover, pressed, held outside,
released outside, checked with the pointer away, and unchecked with the
pointer away. The comparison masks the pointer in hover and pressed.

Under `win95/device-manager/` and `win98/device-manager/`,
`actions-120dpi.png` shows the four-button row in System Properties on
the Device Manager tab. Windows 95 OSR2 was at 1024 × 768 and the crop
starts at (89, 500). Windows 98 SE was at 1280 × 1024 and the crop starts
at (170, 581). The `refresh-states.png` sheets concatenate eight 112 × 28
frames of the Refresh button in the same windows. The order is idle,
pointer hover, focus after clicking, held Space, released Space, held
click, held click after dragging outside, and released outside. The
comparison excludes the cursor rectangles in the hover and held-click
frames.

Under `winxp/device-manager/` and `winxp-classic/device-manager/`,
`console-tree-states.png` contains seven unscaled 27 × 23 frames from the
Console Tree button at 120 DPI. Both XP SP3 guests had a 1280 × 1024
RGB565 desktop. The crop starts at (127, 105) in Luna and (127, 99) in
XP Classic. The sequence is idle, hover, pressed, held outside, released
outside, checked with the pointer away, and unchecked with the pointer
away. The pixel comparison masks the guest pointer in hover and pressed.
The Luna fixture uses client origin (52, 27) for the button in a
632 × 411 client. In the same guest capture, `command-bands-120dpi.png`
contains the 632 × 50 menu and toolbar crop starting at (75, 78).
The background tests use columns 240 through 619 at both 96 and 120 DPI.
The 96-DPI background comes from `device-manager.png`. The bevel checks
compare the menu's bottom row and both toolbar edges at their guest
positions.
The XP Classic fixture uses client origin (52, 28) for the button in a
632 × 420 client. Its `command-bands-120dpi.png` comes from (75, 71)
and measures 632 × 52. The band comparison samples the unobstructed
columns 240 through 619 and the two columns along each outer edge.

The Windows 95 and 98 Start menu files are the 164 × 271 crop at (2, 185) and the
177 × 342 crop at (2, 114) of the OSR2 and SE QEMU guests at 640 × 480 in 24-bit
colour, 96 DPI, with the pointer off the menu and no row selected. They replace
16-colour images. The icons in `data/start-menu/native/1995-classic/` and
`1998-classic/` come from the same sessions: each row was captured again while
selected, and a cell keeps the pixels the highlight left unchanged. Cells are
24 × 24 at x=34 (95) and x=30 (98), four rows below their row's top. Windows
Update is 32 × 32 at (26, 3). Windows 98 paints the 32 × 32 square behind each
resting icon one level below the face (191 against 192). The 98 banner is
`explorer.exe` bitmap 157, 21 × 233, which matches the capture exactly. The 95
banner is cut from the capture, 21 × 130, and differs from the same bitmap in
that guest by five pixels at the end of one row.
The Windows 2000 Start menu file is the 176 × 279 crop at (2, 464) of the
Windows 2000 Professional QEMU guest at 1024 × 768 in 24-bit colour, with the
guest overlay set to 96 DPI and the service pack's Set Program Access and
Defaults shortcut removed. A click on Start opened the menu and the pointer
then parked at (600, 300), so no row is selected. The eight icons in
`data/start-menu/native/2000-classic/` come from the same session. Each row was
captured again under the pointer, and a cell keeps the pixels the highlight
left unchanged. Windows Update is a 32 × 32 cell at (26, 3) of the crop. The
others are 24 × 24 cells at x=30, four rows below their row's top. The XP Classic
Start menu file is the 198 × 343 crop at (2, 401) of the Windows XP
Professional SP3 Classic guest at 1024 × 768 in 24-bit colour, with the overlay
set to 96 DPI, the Classic Start menu enabled and the same shortcut removed. A
click on Start opened it for the account `ref`, the pointer parked at
(600, 300). The guest's 16-bit mode dithers the menu's icons and reduces their
alpha to a mask, so this one frame uses true colour. The same guest at
800 × 600 in 32-bit colour on QEMU's standard VGA adapter gives identical
pixels.

The ten 32 × 32 icons in `data/start-menu/native/2001-classic/` are the cells
Explorer draws in that menu. Explorer builds six of them at run time, so they
come from the large ImageList in the same account's `IconCache.db` after that
capture. `sources.tsv` records each cell's index. The cache holds
premultiplied channels one level above the rounded product. Each PNG stores
the lowest straight value that premultiplies back to the cached one.
The 120-DPI interaction frames below use the guest's separate RGB565 mode.
The Windows 7 Start menu file contains the opaque search area at (8, 675, 260, 721) in
`win7-sp1-aero-start.png`. These rectangles use exclusive right and bottom edges.

### Start menu interactions

The `start-menu/` folders hold unscaled crops of the Programs selection
and the upper-left edge of its cascade. The Classic cascade samples were
captured with the first submenu item selected. Luna includes the
hover highlight and open popup edge for both All Programs and an empty
My Recent Documents. Windows 7 uses the expanded pane and Back state
from the archived `win7allprograms.png` frame.

| Folder | Source resolution and DPI | Programs selection | Popup edge |
| --- | --- | --- | --- |
| `win95` | Windows 95 OSR2, 1024×768, 120 DPI | (155, 467, 158, 503) | (179, 466, 184, 490) |
| `win98` | Windows 98 SE, 1280×1024, 120 DPI | (160, 694, 163, 730) | (198, 693, 203, 717) |
| `win2k` | Windows 2000 Professional, 1280×1024, 120 DPI, RGB565 | (160, 758, 163, 794) | (298, 757, 303, 781) |
| `winxp-classic` | Windows XP Professional SP3 with Classic Start menu, 1280×1024, 120 DPI, RGB565 | (220, 727, 223, 763) | (298, 726, 303, 750) |
| `winxp` | Windows XP Professional SP3 Luna, 1280×1024, 120 DPI, RGB565 | (25, 901, 28, 936) | (162, 575, 167, 599) |
| `win7` | Archived Windows 7 Aero screenshot, 1024×768, 96 DPI | (210, 645, 213, 672) | (8, 261, 13, 285) |

The Luna Recent Documents selection and popup edge crops use
(464, 537, 467, 575) and (467, 539, 472, 563). In the pointer recordings
the last frame request before the Programs popup was 759 ms after the
move, and the first with it was at 853 ms. The equivalent requests for
Recent Documents were at 681 and 777 ms. The recordings sample the
appearance of the popup about every 95 ms.

### Control Panel and Display Properties

Each folder contains native framebuffer crops of the Control Panel client and the named
Display view. XP used the Control Panel icon view on both looks. Windows 7 used its default
category view and the Screen Resolution page. The bounds below exclude the window frames
and use exclusive right and bottom edges.

| Folder | Guest framebuffer and DPI | Control Panel bounds | Display view and bounds |
| --- | --- | --- | --- |
| `win95` | 1024×768, 120 DPI | (92, 115, 499, 424) | Appearance (111, 134, 639, 653) |
| `win98` | 1280×1024, 120 DPI | (220, 243, 1012, 950) | Appearance (165, 188, 693, 707) |
| `win2k` | 1280×1024, 120 DPI | (166, 189, 966, 879) | Appearance (193, 215, 721, 734) |
| `winxp-classic` | 1280×1024, 120 DPI | (166, 189, 958, 758) | Settings (30, 53, 558, 572) |
| `winxp` | 1280×1024, 120 DPI | (166, 246, 958, 806) | Settings (57, 105, 585, 622) |
| `win7` | 1024×768, 96 DPI | (8, 30, 792, 552) | Screen Resolution content (8, 65, 792, 552) |

The Windows 7 crops were taken again on 2026-12-26 from the SP1 guest with Aero glass at
1024×768 and 96 DPI, and replace the earlier 144-DPI ones. The same session gave `run.png`
(16, 542, 413, 716) and the history list `run/history-open.png` and `run/history-down.png`
(79, 459, 399, 611), opened with Alt+Down and then moved by one Down press. The guest's own
command history is listed in `run/history.json`. `control-panel/hover-exit.png` is a composition: its
hover frames repeat the 96-DPI face of `control-panel/hover.png`, not a frame-by-frame recording.

A fresh capture of the Windows 98 SE Appearance tab at 120 DPI matched the
existing (165, 188, 693, 707) crop pixel for pixel. The VM used 256 colors,
the Windows Standard scheme, and solid preview title bars.

The Windows 2000 and both XP guests captured these Control Panel and Display
views in RGB565. Their manifest entries apply the same conversion to the Qt
render before comparing every RGB pixel.

The XP SP3 Luna `themes/winxp/display-properties/` images were captured from
the local reference VM at 1280×1024 and 120 DPI. Running `desk.cpl` opened
Themes, then Ctrl+Tab selected Desktop, Screen Saver, Appearance, and Settings.
All four additional files use the same 528×517 client crop at (165, 245).
The new Settings capture at that origin matched the archived Settings crop.
For `screen-saver-blank.png`, the same guest opened the Screen Saver tab,
then keyboard selection changed the saver to Blank with the 10-minute wait
unchanged. Apply remained enabled and the change was discarded after capture.
Pressing Settings while Blank was pending opened the “Blank Screen Saver”
warning. `screen-saver-settings.png` crops its native client at
(449, 490)–(836, 603) after moving the cursor away.

The Windows 7 manifest's `control_panel_icons` sample all eight category
icons from the 96-DPI Category View. The VM and live Qt crops
use the same physical coordinates.

The Windows 95 OSR2 Control Panel was opened by running `control` at 120 DPI.
The fresh initial client matched the existing 407×309 crop. For
`themes/win95/control-panel/end.png`, End selected System and scrolled the
same window to the final row. The crop retains the native scroll thumb,
selection and status text.
The Windows 95 manifest's `control_panel_icons` sample Accessibility Options,
Display, Fonts, Internet, and Keyboard from the initial client at 120 DPI.
Each 34×34 crop uses the same coordinates in the VM and live render.

`themes/win98/control-panel/display-selected.png` is the Windows 98 SE
Web View at 120 DPI after a single click on Display. Before capture, the
pointer was moved outside the client. The crop uses the same 792×707 bounds
as the initial view and includes the updated sidebar and status text.

`themes/win2k/control-panel/display-selected.png` records the same selected
applet on Windows 2000 Professional at 120 DPI in RGB565. The pointer is
outside the 800×690 client crop at (166, 189).

The Windows 98 SE and Windows 2000 manifest entries for `control_panel_icons`
select 34×34 physical-pixel crops from the original 120-DPI Web View clients.
Tests sample the same coordinates in the live Control Panel, including the
white backdrop and each icon's position on the applet grid.

Both Windows XP SP3 looks have `control-panel/category.png` and
`control-panel/end.png` in their theme folders. Category View was captured
first. Then the sidebar switched to Classic View and End selected Wireless
Network Setup Wizard. Both guests ran at 1280×1024, 120 DPI, in RGB565, with
the pointer outside the crop. XP Classic uses the 792×569 client at
(193, 217). XP Luna uses the 792×560 client at (201, 281).
The `control_panel_icons` rectangles select the Date and Time, Display,
Mouse, Power Options, and Printers and Faxes icons in each guest's existing
Classic View client. Tests compare the same 36×37 physical-pixel rectangles
in the live Qt render, including each icon's position and white backdrop.

The `control_panel_category_icons` rectangles cover all ten tiles in the existing
XP Category View captures. Both XP themes also have a `category-link-hover.png`
with three 100×30 crops of the Appearance and Themes link at idle, hovered, and
after the pointer left. They were recorded on the same guests at 120 DPI in
RGB565. The XP Classic crop starts at (591, 399). The XP Luna crop starts at
(591, 463). Both exclude the cursor. XP Classic changes the link to navy and
underlines it. Luna leaves the ink white and adds the underline.

`themes/win7/display-properties/resolution-picker.png` stacks three unscaled
202×312 crops at (227, 287) from Windows 7 SP1 Basic at 800×600 and 96 DPI.
The first frame follows Alt+R and Alt+Down with 800×600 selected. Up moves
the thumb to 1024×768 in the second. Clicking the 1280×768 label selects it
in the third frame. The pointer is outside the crops. Escape dismisses the
flyout and leaves the choice pending. The guest's resolution stayed at 800×600.

### Native widget and window-frame gallery

Each directory under `themes/*/widget-gallery/` contains four full window captures from the corresponding Windows VM. All six ran at 96 DPI (recaptured on 2026-12-21; Windows 2000, XP Classic, XP Luna and Windows 7 in true colour at 1024 × 768, Windows 98 at 640 × 480). The Windows 7 WDDM guest reported active desktop composition. Its windows and the Linux windows were captured over a black backdrop so the glass samples have the same background. The executable creates Win32 and common-controls widgets and requests visual styles where the guest supports them. The guest supplies the font, decoration, colors and control metrics. The fixture sends `DEFAULT_GUI_FONT` to its child controls. At 120 DPI the Windows 98, 2000, XP Classic and XP Luna captures have identical MS Sans Serif glyph masks for the button, label, entry and labelled checkbox. The Linux gallery therefore explicitly requests the imported 120-DPI stock bitmap font for its client controls; this does not replace the desktop's Tahoma font or caption font.

The Win32 gallery registers its window class without an icon. The Qt and GTK gallery clients use the corresponding default application artwork in the caption. The XP and Windows 7 application PNGs in `data/icons/` come from group 100, language 1033, of the respective reference guest's `System32/user32.dll`. Each is the largest extracted frame (48 × 48, 32 bpp).

To refresh a reference, build the fixture with Clang, LLD, llvm-rc and the MinGW i686 headers and import libraries. Set `MINGW32_SYSROOT` to the MinGW sysroot if necessary.

```sh
tests/visual/gallery/build.sh /tmp/gallery.exe
```

Run the executable from a writable A: drive in the reference guest, with the desktop clear. Capture the full desktop at its native resolution once the gallery appears and the progress indicators settle. Press F2 to give a second window focus and capture the inactive frame. Press F2 again and then F3 to hover the first push button and select the text in the second entry. Capture that frame and copy the guest's `A:\LAYOUT.TXT`. The registration square marks the origin of the client area. This example imports the three PNGs for Windows 2000.

```sh
python3 tests/visual/gallery/import_reference.py --layout LAYOUT.TXT \
    --active active.png --inactive inactive.png --interaction interaction.png \
    --output tests/references/themes/win2k/widget-gallery
```

The fourth capture covers menu and tool bars, tree and table views, password entry, toggled and disabled widgets, and a status bar. Build the second page with `tests/visual/gallery/build.sh /tmp/views.exe views`. Run it in the guest and capture the active window with the entire status bar visible. Import that full desktop PNG with `--views views.png --layout LAYOUT.TXT --output tests/references/themes/win2k/widget-gallery`, substituting the guest's theme folder.

Run the corresponding comparisons with the following command. Each theme gets an isolated installation. KWin reports the position of each window and its activation state, and GTK and Qt report their own control allocations. The tests compare the original-size crops and full windows. The review editor lists **Widget controls**, **Window frame**, and **Widget gallery** under each theme.

```sh
python3 -m pytest -q tests/visual/parity.py -k 'widget_gallery or window_frame_matches_windows'
```

### Classic desktops at 96 DPI, 2026-12-26

These captures replace the 120-DPI files of the same names in the four Classic theme folders. Where an older
paragraph gives a 120-DPI origin for one of them, this table is the current one. All are unscaled QEMU
framebuffer crops from throwaway overlays of the reference guests, with stock window metrics and the pointer
outside the crop unless the state needs it. Windows 95 and 98 ran at 640×480 in True Color (24 bit). Windows 2000
and XP Classic ran at 1024×768 in 24-bit colour.

| File | Origin and size |
| --- | --- |
| `win95/control-panel.png`, `control-panel/end.png` | `control`, then End. (92, 111), 407×313 |
| `win98/control-panel.png`, `control-panel/display-selected.png` | Maximized at 800×600, where the guest display keeps five bits per channel. (0, 19), 800×553 |
| `win2k/control-panel.png`, `control-panel/display-selected.png` | (166, 42), 800×694 |
| `winxp-classic/control-panel.png`, `control-panel/{end,category}.png` | (158, 163), 792×573 |
| `winxp-classic/control-panel/category-link-hover.png` | Idle, near and left, 100×30 each at (470, 323) |
| `win95/file-manager/navigation.png`, `navigation-toolbar.png` | My Computer, (58, 77), 520×41 and 520×47 |
| `win98/file-manager/navigation.png` | My Computer, (4, 22), 500×95 |
| `{win2k,winxp-classic}/file-manager/navigation.png` | My Computer, (48, 67), 520×74 and (136, 155), 520×82 |
| `*/start-menu/programs-selection.png` | 3×36 at (132, 186), (145, 155), (222, 507) and (222, 507) for 95, 98, 2000 and XP Classic |
| `*/start-menu/programs-popup.png` | 5×24 at (160, 185), (173, 154), (250, 506) and (250, 506), in the same order |
| `{win2k,winxp-classic}/device-manager/console-tree-states.png` | Seven states, 27×25 at (187, 24) and 27×23 at (127, 90) |
| `win2k/device-manager.png` | (4, 24), 630×25 |
| `win98/taskbar/start-button/*.png` | (2, 456), 54×22 |
| `win95/shutdown/radio-states.png`, `win98/shutdown/radio-states.png` | Three states, 218×66 at (204, 199) and 148×64 at (216, 160) |
| `win98/shutdown/button-states.png` | OK, Cancel and Help rows; idle, hover and held columns; 80×24 each from (220, 238) |

Solid focus rectangles and a missing `#dfdfdf` inner light in older 9x captures came from their 16-colour mode.
In True Color the focus rectangle is dotted and a selected icon is blended evenly with the highlight colour.

The Display Properties pages are 398×423 crops of the sheet's client area. `win98/display-properties/web.png` and
`win2k/display-properties/web.png` show the Web tab, reached with Ctrl+Tab. Control positions follow the dialog
templates in each guest's `desk.cpl`, `shell32.dll`, `shdoc401.dll` and `themeui.dll`. The small desktops on the
Settings monitor, the Energy Star logo, the wallpaper list icons and XP's Recycle Bin under
`runtime/data/control-panel/native/` were cut from these same captures. The XP monitor is vector art measured from them.

Windows 98 has no Blank Screen saver. Its lock-screen captures use 3D Text showing a single space.

The Windows 2000 and XP Classic `motion/title-strip.json` speeds were remeasured at 1024×768 and 96 DPI by dumping
the framebuffer at about 650 frames per second. The Windows 95 and 98 speeds are the earlier recordings. Those
guests run on an emulated CPU, and repeated recordings of the same strip on Windows 98 ranged from about 2 to 7
pixels per millisecond with the sampling rate, so a new measurement would not be more accurate.

At 96 DPI the installed artwork changed with these captures, and this replaces the frame numbers given above for
the 120-DPI taskbars:

- Quick Launch and Notepad 16×16 frames are the guests' eight-bit ones. Windows 98 uses `SHELL32.DLL` 35/294,
  `IEXPLORE.EXE` 32528/5, `MSIMN.EXE` 2/4 and `NOTEPAD.EXE` 2/8. Windows 95 uses `NOTEPAD.EXE` 2/4, and Windows 2000
  uses 2/8. XP Classic uses the alpha frame 2/9.
- XP's shell blends its image lists one level brighter than plain alpha. The `icons/desktop/2001` pictures and XP's
  Notepad carry that level in their colours, so they equal the guest's desktop when Plasma blends them.
- `data/toolbar-icons/1998` holds the coloured Explorer buttons from the guest's `BROWSEUI.DLL`. Its bitmaps and tiles
  are listed in `data/toolbar-icons/sources.tsv`.

### Windows XP Luna at 96 DPI, 2026-12-26

These captures replace the 120-DPI and RGB565 files of the same names in `themes/winxp/`. Where an older paragraph
gives a 120-DPI origin for one of them, this table is the current one. All are unscaled QEMU framebuffer crops from a
throwaway overlay of the SP3 guest at 1024×768 in 24-bit colour.

| File | Origin and size |
| --- | --- |
| `desktop.png`, `desktop/context-menu.png`, `desktop/hover-band.png` | (0, 0), 1024×738; (300, 200), 132×140; (412, 203), 1×17 |
| `taskbar/populated.png`, `taskbar/start-button/*.png` | (0, 738), 420×30 and 100×30 |
| `start-menu/programs-selection.png`, `programs-popup.png` | (20, 666), 3×28; (145, 385), 5×24 |
| `start-menu/recent-selection.png`, `recent-popup.png` | (369, 361), 3×30; (372, 363), 5×22 |
| `run/96dpi-*.png`, `run/history-{open,down}.png` | (6, 577), 341×154; (60, 427), 275×210 |
| `device-manager/console-tree-states.png` | Seven states, 27×23 each at (127, 96) |
| `file-manager/navigation.png` | (48, 88), 520×86 |
| `control-panel.png`, `control-panel/category.png` | (92, 146), 792×566 |
| `control-panel/end.png` | (26, 59), 792×566. XP shows the item's tooltip as soon as End selects it, so the strip it covers, 314×32 at (286, 468) in the crop, is taken from another frame of the same recording |
| `control-panel/toolbar-states.png` | Thirteen states, 380×38 each at (26, 83): Up, Search, Folders, Views, Back and Forward under the pointer; Up, Search, Views, Back and Forward held down; the arrows of Back and Forward held down |
| `control-panel/category-link-hover.png` | Idle, near and left, 42×30 each at (396, 309), clear of the descenders that touch the underline |
| `display-properties.png`, `display-properties/*.png` | 398×423 sheets; the saver's message box is 312×94 |
| `shutdown/button-states.png` | Stand By, Turn Off and Restart rows, 35×35 each at (410, 270), (496, 270) and (581, 270). Focus moved by keyboard stands in for the hover, which shows the same pixels wherever the pointer does not cover them |
| `shutdown/cancel-states.png`, `keyboard-focus-*.png` | Cancel 63×24 at (598, 356); the others as above |
| `sequence/{01,03,04}-*.png` | Whole 1024×768 frames of automatic log-on, the greyed desktop and shutting down |
| `start-menu-programs/*.png` | The 32×32 icons of the menu's seven programs, extracted from the guest's own executables |

The guest was driven from the keyboard, so its Start menu, Run box, shutdown chooser and Display Properties underline
their access keys. The fixtures ask for the same state.
