# chicago95-plasma

A classic desktop for KDE Plasma 6, inspired by Windows 95, pixel for pixel, on Wayland.

![Screenshot](screenshot.png)

This repository holds everything Plasma-specific that sits on top of
[Chicago95](https://github.com/grassmunk/Chicago95): a generated Aurorae
window decoration, a generated Plasma style, three taskbar plasmoids, a
cascading Start menu, a classic notification daemon, Clippy, the Shut Down
dialog, a screensaver runner, the log on and lock screens, and the
configuration that ties it together.

This README is the map. [docs/PLAYBOOK.md](docs/PLAYBOOK.md) explains how the
code is organised and how a change is proven, for anyone working on it.

Built and tested on Fedora 44, Plasma 6.8.2 (Wayland), 3840x2160 at 1.5x.

## The six looks

Setup offers six looks, from 1995 through Windows 7 Aero.
Each image below shows the look's boot screen, log on and a populated 800×600
desktop, then its taskbar idle, with open windows, crowded, and overflowing
(Quick Launch and tray chevrons). They are rendered from the real components by
`tests/render_report.py`.

### 1995 look

![The 1995 look showcase](docs/compare/showcase-1995.jpg)

### 1998 look

![The 1998 look showcase](docs/compare/showcase-1998.jpg)

### 2000 look

![The 2000 look showcase](docs/compare/showcase-2000.jpg)

### 2001 look (Windows XP Classic)

![The 2001 look showcase](docs/compare/showcase-2001.jpg)

### Luna look (Windows XP)

![The Luna look showcase](docs/compare/showcase-luna.jpg)

### Windows 7 (Aero, in progress)

Choose Windows 7 in Setup or run `./install.sh --look=aero` to select the glass window frames, 40-pixel superbar,
searchable two-column Start menu, application controls, icon set, sign-in screen and boot screen.
GTK 3 and GTK 4 load the bundled theme. Qt applications use the Windows7Aero theme when the Qt 6 Kvantum plugin is installed.
Choose **Wobble with live blur** during Setup, or add `--wobbly=blurred` to the install command, to keep the glass blurred while dragging. You can also change this under **Control Panel → Display → Effects → Wobbly windows**.

For the title halo, frame reflections and backdrop-dependent afterglow on Plasma 6.8 Wayland, install the native
decoration and glass effect before applying the preset. [Native build instructions and rendering limits](runtime/aero/README.md).

![The Windows 7 Aero frames and superbar showcase](docs/compare/showcase-aero.jpg)

The controls of each look (Qt, GTK 3, GTK 4, Plasma and the window
decoration) are in `docs/compare/showcase-controls-<look>.jpg`.

### Looks are presets of components

Open **Control Panel → Themes** to apply a desktop theme, including its icons, colours, window frames, taskbar, Start menu, sign-in and boot screens, and sounds. **Control Panel style** follows the desktop by default. To override it in Setup, use `--control-panel-style=classic|luna|aero` or restore the default with `--control-panel-style=auto`. Reopen Control Panel after applying a style change.

The Windows 7 visual audit lists the components compared with an original SP1 installation, the measured differences and the remaining coverage gaps. [Windows 7 pixel audit](docs/windows-7-pixel-audit.md)

Both XP presets select the Windows XP sound scheme. Choose it independently with `--sounds=WindowsXP` or under **Control Panel → Sounds**. The scheme includes all 26 recordings from the default XP archive, converted to Ogg Vorbis. [Sound archive](https://lelegofrog.github.io/winwavxp.html)

A look is a preset. It fills in the window decoration, the controls (widget style), the taskbar, the Start
menu and the login screen, and each of those can be chosen on its own in the Control Panel or with a flag, so
a 1995 desktop can have the Luna taskbar:

```
./install.sh --look=1995 --taskbar-style=luna
./install.sh --look=luna --start-menu-style=2001
```

The flags are `--decoration`, `--widget-style`, `--taskbar-style`, `--start-menu-style` and `--login-style`.
A Luna taskbar is 30 pixels high and switches Plasma's desktop theme, so tooltips and popups follow it.
Selecting `--look=luna` restores XP's taskbar height, default button width, and text-only hover tooltips.
Use `--panel`, `--task-button-width`, or an explicit `--settings` file to override those defaults.

## Layout

Edit theme sources under `themes/{classic,luna,aero,shared}/`. The table lists paths **inside `runtime/`**, the package that Setup installs. Run `./install.sh` from the checkout root.

| Folder                 | Contents                                                                                                                                                                                                                                                                                                                                                                                |
| ---------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `aurorae/`             | `make_chicago95_aurorae.py`, `bevel.py`, Start button images, and the generated theme under `theme/`                                                                                                                                                                                                                                                                                    |
| `plasma-style/`        | `make_chicago95_plasmastyle.py` and the generated style under `theme/`                                                                                                                                                                                                                                                                                                                  |
| `luna/`                | The Windows XP Luna components: `aurorae/` decoration, `plasma-style/`, `plasmoids/` overlays (Start button, task buttons, tray box), `lib/` (widget style, Start menu, Turn Off dialog), `sddm/`, `splash/`, `plymouth/`, `palette.py`; nothing in it is shared with the flat looks (see `luna/README.md`)                                                                             |
| `plasmoids/`           | `org.chicago95.start`, `org.chicago95.tasks` (Quick Launch and task buttons), `org.chicago95.trayframe`, `org.chicago95.clock`                                                                                                                                                                                                                                                          |
| `bin/`                 | `chicago95-startmenu`, `chicago95-notifyd`, `chicago95-clippy`, `chicago95-shutdown`, `chicago95-screensaver`, `chicago95-sysprops`, `chicago95-devmgr` (Device Manager, read-only, from lshw), `chicago95-k8sview` (the Kubernetes cluster as a device tree), `chicago95-dialup`, `chicago95-deezer`, `chicago95-control-panel`, `chicago95-askpass`, `chicago95-run` (the Run dialog) |
| `lib/`                 | `chicago95ui.py`, the shared PySide6 look module                                                                                                                                                                                                                                                                                                                                        |
| `data/`                | Menu stylesheet for plasmashell, tray arrow, Clippy sprites and sounds, KRunner QML override, fastfetch preset                                                                                                                                                                                                                                                                          |
| `data/sound-themes/`   | Freedesktop sound themes for Windows 98, the 16 Plus! 98 schemes, Windows 2000 and Windows XP, built by `setup/make_sound_themes.py`                                                                                                                                                                                                                                                    |
| `data/toolbar-icons/`  | Windows 95, 98 and 2000 Explorer toolbar buttons (Back, Up, Cut, Copy...), installed as the `Chicago95-Toolbar` icon theme over the look's icon set; 95 and 2000 built by `setup/make_toolbar_icons.py`                                                                                                                                                                                 |
| `config/`              | Colour scheme, KWin rules, systemd drop-in and unit, environment.d, autostart entries, Thunar, xsettingsd, GTK CSS, Dolphin toolbar, Firefox `user.js`                                                                                                                                                                                                                                  |
| `kwin-scripts/`        | `chicago95windows`, the taskbar menu's Cascade Windows, Tile Windows and Minimize All Windows with Undo, a KWin script                                                                                                                                                                                                                                                                  |
| `kwin-tabbox/`         | `chicago95`, the Alt+Tab switcher layout: the classic icon box, or window previews                                                                                                                                                                                                                                                                                                      |
| `config/desktop/`      | The desktop icons' links: My Computer, Network Neighborhood (My Network Places on 2000), Recycle Bin, My Documents                                                                                                                                                                                                                                                                      |
| `kwin-effects/`        | `chicago95notifications`, the slide-in effect; `chicago95zoom`, the title bar zoom                                                                                                                                                                                                                                                                                                      |
| `lockscreen/`          | The `contents/lockscreen` override for the Plasma desktop shell                                                                                                                                                                                                                                                                                                                         |
| `splash/`              | `chicago95.splashscreen` KSplash package                                                                                                                                                                                                                                                                                                                                                |
| `install.sh`, `setup/` | Chicago95 Setup: detection, component and option screens, install steps                                                                                                                                                                                                                                                                                                                 |
| `uninstall.sh`         | Removes what Setup installed and restores backups                                                                                                                                                                                                                                                                                                                                       |

## Requirements

KDE Plasma 6 and `git`. Setup handles the rest:

- It clones [grassmunk/Chicago95](https://github.com/grassmunk/Chicago95) to
  `~/src/Chicago95` when no checkout is found (themes, icons, cursors, sounds
  and the More Perfect DOS VGA font come from it). Point `CHICAGO95_SRC` at an
  existing checkout to reuse it.
- When Python modules are missing it shows the package command for your
  distribution and offers to run it with `sudo`. On Fedora that is:

```
sudo dnf install python3-pyside6 python3-pyxdg python3-dbus python3-gobject \
    thunar xsettingsd tumbler qmmp qmmp-plugin-pack \
    xscreensaver-extras xscreensaver-gl-extras
```

The MS W98 UI font can't be redistributed. Drop the OTF into
`~/.local/share/fonts` before running Setup, or pick another family with
`--font=`.

Windows 95 and 98 can also use MS Sans Serif from your own VM. Copy
`SSERIFE.FON` and `SSERIFF.FON` from the guest's `WINDOWS\FONTS` directory
into a local folder. With Python FontTools installed, run
`python3 setup/import-win9x-fonts.py 95 /path/to/fonts` for Windows 95 or
`python3 setup/import-win9x-fonts.py 98 /path/to/fonts` for Windows 98.
The importer creates local TrueType fonts for 96 and 120 DPI. If an earlier
import shows broken or pale strokes, rerun the importer and reopen the app
to load the continuous glyph outlines. Run uses them on the matching look,
and Setup selects them for KDE and GTK when the default font is selected
at those scales. For Windows 95 it also
imports the 10-point face used by desktop icon labels.
Include `VGASYS.FON` and `8514SYS.FON` to import the System font used in
the Windows 95 Appearance preview.

For Windows 2000, XP Classic, XP Luna and Windows 7, use
`python3 setup/import-windows-nt-fonts.py <2000|xp|7> /path/to/fonts`
with the source VM's Fonts folder. Import Tahoma for Windows 2000,
Tahoma and Trebuchet MS for XP, and Segoe UI for Windows 7. The Windows 7
import also takes Microsoft Sans Serif, which older dialogs use, and Tahoma
(`tahoma.ttf`), which Shut Down and Taskbar Properties use. The Run dialog,
Control Panel home and Screen Resolution letter their text at Windows 7's own
widths once Segoe UI is imported. Setup uses the
installed fonts when you apply the corresponding look.

## Install

```
git clone https://github.com/gedaiu/chicago95-plasma ~/src/chicago95-plasma
cd ~/src/chicago95-plasma
./install.sh
```

Run `./install.sh --gui` to open the graphical installer from a Plasma desktop session.
It uses Python 3 and PySide6. After selecting components, choose a Windows theme or **My Linux setup**. The Linux option previews the current display settings and supported Plasma font, pointer size and file manager preferences. It uses distribution branding and fills the remaining settings from your saved Chicago95 configuration or the standard defaults.
**Lightly customize** walks through five common settings. **Customize all** walks through
every setting. Each step includes a preview and a button to restore the theme default.
The review page offers **Dry run** and **Install**. The checklist follows the running installer through file copying and final tasks. A successful installation opens the completion page, where you can inspect the log and click **Finish**. To try the wizard with installation disabled, run `./install.sh --gui --dry-run`.

To install parts without Setup, or to see what goes where, follow
[Setting up Chicago95 by hand](docs/manual-setup.md).

By default, Setup runs as a full-screen text installer in the classic
style: it collects information about the computer, lets you pick
components and options, copies files with a progress bar, and reloads
Plasma.

It detects the distribution and package manager, the Plasma version, the
primary screen's logical resolution and scale, an existing Chicago95
checkout (or clones one), the XScreenSaver hack directory, the Firefox
profile in daily use, whether Thunar and qmmp are installed, and missing
Python modules, with the install command for your distribution.

Components, each optional: Chicago95 base theme, decoration and Plasma
style, animations, taskbar plasmoids, Start menu (with the Run dialog and the keys), Shut Down dialog, notifications,
Office Assistant, extra tools, Control Panel, sound scheme, desktop background, desktop icons, Alt+Tab, screensaver, Winamp, Explorer (Thunar or
Dolphin), lock screen, splash screen, boot screen (Plymouth), login screen
(SDDM), Firefox colours. GTK programs on Wayland, Firefox among them, draw their own title
bars: the look writes its title bar colours, active and inactive, into GTK's `gtk.css` so
they match the window manager's.

Selections are the selection colour under white text everywhere: drop-down
rows, selected desktop icons and KRunner's current result (its results view is
a QML override under `data/qml`, loaded ahead of Plasma's through
`QML_IMPORT_PATH`); a row that is only under the pointer keeps black text and
gets an outline instead.

Toolbar icons in every program are grey until the pointer is over them, as
Explorer's were: KDE's icon effects for Qt programs, a GTK CSS rule for the
rest, and for Plasma's own buttons (KRunner, the tray's popups, widgets) one
file of Plasma's components module shadowed under `data/qml`; Setup links the
rest of that module from the system's copy.

Setup remembers: the components and choices of earlier runs are the defaults
of the next one (flags and the screens still change them), so a reinstall or
an update keeps your set-up with a few ENTERs.

Options are pre-filled from detection and editable on the Setup Options
screen or as flags:

| Flag                                 | Default                         | Effect                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 |
| ------------------------------------ | ------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `--screen=WxH@scale`                 | detected                        | Display geometry and scale for boot artwork, login, desktop positioning and X11 DPI                                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| `--panel=28`                         | 28                              | Taskbar height used in the window rules                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                |
| `--explorer=thunar` or `dolphin`     | Thunar if installed             | Which file manager gets the Explorer setup                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| `--saver=deepstars`                  | deepstars                       | Screensaver, also chosen and previewed on its own Setup screen: the classics (`deepstars` Flying Through Space, `beziers` Curves and Colors, `marquee`, `qix` Mystify Your Mind, `blank`, `flowerbox`, `flyingobjects`, `maze3d`, `pipes`, `fliptext`) and `flyingtoasters`, `flurry`, `glmatrix`, `bsod`; each is an XScreenSaver hack with the options that make it look the part                                                                                                                                                    |
| `--idle=5`                           | 5                               | Minutes before the screensaver starts                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| `--cursor=48`                        | 48 at fractional scale, else 32 | Cursor size                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            |
| `--clippy=yes` or `no`               | yes                             | Start the Office Assistant at login                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| `--quick-launch=yes`, `no` or `auto` | auto                            | Show the Quick Launch (program shortcuts beside Start) on the taskbar; auto shows it from the 1998 look on, as the originals did. Right-click a task to add its program, right-click a shortcut to remove it, or drop programs on it. Drag the separator at its docked edge to carry it to the other end of the taskbar, beside Start or before the tray; drag the separator facing the task buttons to size it, and a chevron lists the shortcuts that do not fit. Drag a task button or a shortcut along the taskbar to reorder them |
| `--task-button-width=160`            | the look's own                  | Longest a window's button on the taskbar may be, in pixels                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| `--settings=FILE`                    | none                            | Choices saved by the Control Panel (`KEY=value` lines, never executed), applied over the defaults; Setup saves its own choices to `~/.config/chicago95/setup.conf`                                                                                                                                                                                                                                                                                                                                                                     |
| `--font="MS W98 UI"`                 | MS W98 UI                       | UI font family, applied if installed                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| `--font-scope=everywhere`            | everywhere                      | Where the UI font goes: `everywhere` (all programs, also web pages that ask for the system font), `desktop` (window title bars only) or `none`; Setup asks when the flag is missing. The Start menu, notifications, Clippy, Shut Down and the login screen always use it                                                                                                                                                                                                                                                               |

Use `--font-smoothing=yes` to opt in to grayscale text smoothing, or change **Smooth theme text** in **Control Panel → Fonts**. The default uses the rendering settings of the selected look.

Use `--windows-text=yes`, or tick **Windows 7 coloured text** in **Control Panel → Fonts**, to draw text as Windows 7's ClearType does. It is off by default. Setup builds a small library (it needs a C compiler, `pkg-config` and `freetype-devel`), draws a line of text with it, and switches the option on only if that works. Every program started after the next log on loads the library through `LD_PRELOAD`. GTK 4 programs keep grey smoothing, and programs that bring their own FreeType, such as Firefox, keep their own text.

If a program misbehaves, start it with `LD_PRELOAD= program` to check whether the library is the cause. Turn the option off and log out to remove it from every program.

### Control Panel

![The Control Panel](docs/control-panel.png)

With the Windows 7 Control Panel style, the home page groups settings into eight categories. Choose **Appearance and Personalization → Change the theme** to open the theme selector, or use **View by** to switch to large or small icons. [Windows 7 Category View](docs/compare/aero-control-panel-category.png)

`chicago95-control-panel` (Start, Settings, Control Panel, or Properties in the
right-click menu of the Start button and the taskbar) is one Windows 98
Explorer-style window for every choice Setup asks and more. It covers colours,
icons, the desktop background, the screensaver with Preview, the taskbar, Quick
Launch, the Start button and menu, the login screen, the booting screen, sounds,
fonts, the mouse and the file manager, most with live previews. Booting Screen
picks the start-up screen on its own: the classic picture or the 2000 page with
its progress bar, whatever the login style; it is `BOOT_STYLE` in `setup.conf`
and `--boot-style=classic|2000|luna|vista|7|8|8.1|10|11` for Setup. Vista through Windows 11 also support editable logos, text, colors, fonts and animation sheets; see [post-XP boot themes](docs/post-xp-boot.md). After log on, while Plasma
starts, the 9x theme shows an hourglass over the desktop colour. The Windows 2000
status dialog and the XP and Windows 7 welcome screens update their messages
when Plasma reports a new startup stage. KWin's
log on fade (Effects, "Log on and log off") then fades it into the desktop.
Apply sets only what changed: a clock or
Start button option goes straight into the running taskbar, a colour or pointer
size into its own settings, without copying the theme again or restarting the
shell. The login and boot screens still ask for the administrator password, and
only when a choice they show changed.
Distro Setup holds every name, text and logo the screens show (the Start button
and menu, the log on, boot and loading screens, the Shut Down dialog) on one page,
with a preview of each screen; the pages they come from keep their own fields, and
an Apply on either shows on the other. Its "Use this computer's system" button
fills them from the running distribution (`/etc/os-release` and its logo icon),
as Setup's `--branding=distro` does; Setup asks the same question once, with the
detected system first, and `--branding=windows` keeps the look's Windows names.
Display opens its own
Display Properties window with the original's tabs, and its Effects tab picks the
animation of each event with a speed slider from Off to Slow. Classic sets every
list to what the look's Windows did, and the choices live in `setup/animations.conf`.

Back, Forward, Up and the clickable address bar move between pages, and only one
window runs at a time. The panel saves `~/.config/chicago95/setup.conf` and runs
Setup again for only what changed. Its Updates page compares the installed
version with the published one and offers Check now and Install update. Clippy
runs the same check once a day after login and says so in a balloon when a newer
version is out.

Other modes: `--yes` takes every default without questions,
`--components base,look,taskbar` installs only those, `--dry-run` writes
nothing and logs every action, `--plain` replaces the full-screen UI with
plain output.

Setup starts with an intro screen, waits for ENTER (Next) on every page
and lists each file as it copies it. When Chicago95 is already installed it
offers Reinstall, Uninstall or Exit.

Every file Setup replaces is backed up to
`~/.local/share/chicago95/backup-<date>/`, and every file it writes is
listed in `~/.local/share/chicago95/installed-files.txt`. A reinstall adds
to that list and never backs up a file Setup wrote itself, so the backups
always hold your originals. `./uninstall.sh` reads the list, removes the
files and window rules, restores the oldest backup of each file and
switches Plasma back to Breeze. Window rules are merged into an existing
`~/.config/kwinrulesrc` as text, so your own rules are kept.

At the end Setup offers to replace your panels with the Chicago95 taskbar
(the old layout is backed up) and to log out, which the autostart entries
need. It does neither without a yes.

The screensaver runs from Plasma's power management
(`~/.config/powerdevilrc`, "Run script" after the idle time), because
Wayland does not give the idle time to ordinary programs. Any key, click or
mouse movement ends it.

The "Boot screen" and "Login screen" components ask for the administrator
password on the Setup screen and list the exact commands first. The boot
screen copies `~/src/Chicago95/Plymouth/Chicago95` and rebuilds the boot
image with `plymouth-set-default-theme -R`; with the 2000 boot style it
instead renders our 2000 loading screen at the monitor's size
(`bin/chicago95-splash-image`) and installs it as `Chicago95-2000`, a
Plymouth script theme (`plymouth/Chicago95-2000`) that fills in the progress
blocks as the system boots. The logo, labels and bar follow the desktop UI
scale. Extra screen space goes around the branding, and the strip stays
at the bottom. During boot, shutdown, and reboot, the line
beneath the bar shows one running systemd service job, such as
`Stopping NetworkManager.service`. It returns to the configured footer
between jobs. Setup renders the artwork at the physical output resolution and
requests a native-pixel Plymouth canvas unless an administrator has set a
device scale. Uninstall restores the previous theme and scaling.

The "Login screen" component asks for the administrator password on the
Setup screen, installs the Chicago95 log on dialog from `sddm/Chicago95Plasma` (with the UI font, which the greeter cannot read from your home) and
writes `/etc/sddm.conf.d/zz-chicago95.conf`. When Plasma has a saved monitor
layout, Setup copies it to the SDDM account so a KWin Wayland greeter uses the
desktop’s resolution, orientation and scale. SDDM reads that folder in name
order and the last file wins, so the `zz-` name beats a leftover theme
setting from another file there. Both are off with `--yes`; ask for them with
`--components=plymouth,sddm`.

## Desktop, keys, Alt+Tab and the taskbar's menu

The desktop icons are links in `~/Desktop` (My Computer, Network Neighborhood, Recycle Bin, and My Documents
from the 1998 look on), shown by Plasma's Folder View at the originals' 32px with two label lines; Display
Properties > Effects picks the set. Folder View's rows are 90px apart where the originals' were 75, and its
labels keep their shadow.

The originals' keys: the Windows key alone and Ctrl+Esc open the Start menu, Win+R the Run dialog, Win+E Explorer,
Win+D and Win+M show the desktop, Win+F Find. They are service shortcuts in `kglobalshortcutsrc` and take effect
at the next login (Setup offers to log out). The Run dialog is the 1995 original's, pixel for pixel
(`tests/test_run_reference.py`), with a twist: as you type, programs, commands on the PATH, folders and files that
match are listed under the field; Enter runs the first, or the typed line as it is.

Alt+Tab is our KWin switcher layout, measured from Windows 95: a
379px grey box with the windows' icons in 48px cells, seven to a row and further rows below, the chosen one in a
1px navy frame, and its title in bold in a sunken field under them. Taskbar > Taskbar Options' "Window previews"
(Off, Small, Medium, Large) switches both it and the task buttons' tooltips to live previews of the windows at
that width; the tooltips are otherwise the flat pale yellow title.

A right-click on the taskbar offers the Quick Launch, Cascade Windows, Tile Windows Horizontally, Tile Windows
Vertically, Minimize All Windows, the Undo of the last of those, and Properties. The arrangements are a KWin
script (`kwin-scripts/chicago95windows`) measured from the Windows 98 originals: Cascade steps 22 right and 21
down with every window seven eighths of what is left; Tile splits the work area into equal columns or rows, a grid
past four windows.

## GTK and GNOME programs

GTK programs on Wayland draw their own title bars, and libadwaita programs
(GNOME Files among them) put their toolbar in it. Setup's title bar block in
`~/.config/gtk-3.0/gtk.css` and `~/.config/gtk-4.0/gtk.css`, generated by
`lib/gtk_header.py`, turns them back into 9x windows:

- an 18px title strip in the window manager's active and inactive colours,
  with the title and the 16×14 window buttons in it (drawn from the window
  decoration's own glyphs), over the toolbar on the face colour;
- the 4px raised window frame, dropped when the window is maximized or tiled;
- square 22px toolbar buttons, and the header no longer fades when the window
  loses focus;
- in GNOME Files, the path bar as Explorer's sunken Address bar, the location
  entry (Ctrl+L) the same size, and the list view's column headers edge to
  edge, as in Explorer's Details view.

The block follows the look's colours and is rewritten whenever they change.

## Resolution

Wayland does not let clients position their own windows, so the Start
menu, Clippy and the notification column are placed by KWin rules that
Setup computes from the screen size and taskbar height. After a
resolution change, rerun
`./install.sh --components startmenu,notifications,clippy`.

## Fractional scaling

MS W98 UI is a pixel font drawn on an 11px grid. At 1x and 2x it is drawn
unsmoothed, as sharp as the originals' text. On a fractional scale such as
1.5x Setup smooths it at every size instead
(`~/.config/fontconfig/conf.d/60-chicago95-pixel-font.conf`): GTK 4 picks the
font's rendering at its logical size and draws it at the screen's, so an
unsmoothed 11px would come out jagged at 16.5.

At 125% on Wayland, a GTK 3 app can draw sharp text into a 2× buffer and
still appear softened on screen. In the 120-DPI Windows 98 comparison, the
pressed button label has two colors in both the VM and GTK's buffer, then
52 shades after composition. Setting `GDK_SCALE=1` for the app produced
the same capture. KWin 6.8.3 uses linear filtering for shared-memory window
buffers and exposes no per-window rule for that filter.
[KWin texture implementation](https://github.com/KDE/kwin/blob/v6.8.3/src/scene/opengl/texture.cpp#L181-L196)

X11 programs on a scaled screen get `Xft.dpi` and KDE's `forceFontDPI` at
96 × scale (144 at 1.5x), with no `QT_SCALE_FACTOR` anywhere. Wine and Steam
follow neither, so Setup also sets Wine's own DPI (`LogPixels` in the default
`~/.wine` prefix) and `STEAM_FORCE_DESKTOPUI_SCALING` in
`~/.config/environment.d/chicago95-scale.conf`. Run `winecfg` (Graphics,
Screen resolution) for any other Wine prefix.

## Building the Classic theme for Setup

Edit the input folder at `themes/classic/`. Each preset in `presets/{1995,1998,2000,2001}/style.scss` inherits shared settings from `presets/_classic.scss`. Setup reads the generated `looks/<year>.conf` files.

| To change                                             | Edit inside the Classic folder                                                     |
| ----------------------------------------------------- | ---------------------------------------------------------------------------------- |
| A shared widget or KWin window element                | `widgets/<widget>/`, including `titlebar/<button>/` and `window-frame/`            |
| An application-specific widget                        | `apps/<application>/widgets/<widget>/`, for example `apps/thunar/widgets/toolbar/` |
| Desktop icons, toolbar buttons or quick-launch images | `icons/desktop/`, `icons/toolbar/` or `icons/quick-launch/`                        |
| Desktop palette, shortcuts and fonts                  | `desktop/`                                                                         |
| Login, lock, boot, shutdown or splash artwork         | `screens/<screen>/`                                                                |
| Bundled sound schemes                                 | `sounds/`                                                                          |

The shared KWin effects live in `themes/shared/effects/{window-zoom,notifications,shutdown}/`. Each effect has a `style.scss` for its timing or geometry. For example, edit `$duration-ms` in `window-zoom/style.scss` to change the title-strip animation. The build writes the effect packages into `kwin-effects/` for Setup.

Shared Plasma applet code lives in `themes/shared/widgets/`, window-management scripts in `themes/shared/desktop/`, and the Plasma splash entry point in `themes/shared/screens/splash/`. The Classic splash images and 2000 boot service belong to `themes/classic/screens/`. To verify these packages, `make check-css` rebuilds them in an empty directory and checks the runtime files against the checkout.

For palette-aware Plasma and Aurorae widgets, the shipped `*.base.svg` is the initial artwork. Setup redraws it when applying the palette. To keep custom artwork across palette changes, add a sibling with the same name minus `.base`, for example `widgets/task-button/plasma.svg`. Keep the stock SVG element IDs so the desktop can find each state.

Run `npm ci` once with Node 22.18 or later, then `npm run build:css` to update the repository files consumed by Setup. Run `make check-css` to verify those files against a fresh build. To inspect just the Classic package in an empty directory:

```sh
node tools/build-theme.ts themes/classic /tmp/classic-package --setup-layout classic
```

This emits the theme files at their Setup-relative paths. Run `./install.sh --plain --yes --dry-run --look=1998` from the checkout to preview a preset. Setup continues to obtain the upstream Chicago95 GTK theme, cursor set, base icons, and release-specific icon packs through its existing installation steps.

## Building Luna and its system screens

Luna's source folder is `themes/luna/`. The preset is `presets/luna/style.scss`. Widget and application folders hold SCSS, artwork, and native templates. The TypeScript build uses Python 3 to render the existing GTK 3/4, Kvantum, Plasma and Aurorae assets. Setup uses the compiled package. Luna supplies the XP artwork, including the 2001 desktop and toolbar icons, login banners, and Bliss wallpaper. The combined build installs those assets at the paths used by both Luna and the 2001 Classic preset. The Windows XP sound scheme is shared with Classic.

| Screen        | Source inside `themes/luna/`                                                            | Setup output                   |
| ------------- | --------------------------------------------------------------------------------------- | ------------------------------ |
| SDDM login    | `screens/login/` including `widgets/account-tile/`                                      | `luna/sddm/`                   |
| Plymouth boot | `screens/boot/` including the descriptor, script template and artwork at both densities | `luna/plymouth/Chicago95-XP/`  |
| Plasma splash | `screens/splash/`                                                                       | `luna/splash/`                 |
| Lock screen   | `screens/lock/`                                                                         | `luna/lockscreen/`             |
| Shutdown      | `screens/shutdown/`, using the status screen in `screens/splash/`                       | `luna/lib/` and `luna/splash/` |

Change `$sky-color` in `screens/login/style.scss` to recolor the greeter, or `$refresh-rate` in `screens/boot/style.scss` to change the Plymouth animation rate. The login, lock, and splash entry points shared by several looks live in `themes/shared/screens/`. Setup handles system installation and boot-image activation separately.

Run `npm run build:css` to rebuild in place or use the following command to inspect a separate package. `make check-css` verifies the compiled files. A fixed widget SVG such as `widgets/task-button/plasma.svg` or `widgets/titlebar/close/aurorae.svg` takes precedence over generated artwork on subsequent desktop redraws.

```sh
node tools/build-theme.ts themes/luna /tmp/luna-package --setup-layout luna
```

## Building Aero and running Setup

Edit the Windows 7 preset in `themes/aero/presets/aero/style.scss`. Aero's `screens/` folder holds its greeter, lock, startup, and shutdown assets. Its `widgets/` folder holds the Plasma, GTK, and KWin components. For example, change `$background` in `screens/login/style.scss` or `$icon-size` in `widgets/task-button/style.scss`. The external compositor, cursor, and login-art dependencies are installed through the existing Setup steps.

```sh
npm run build:css
./install.sh --plain --yes --dry-run --look=aero
```

All three themes compile into `runtime/`, which also contains Setup's application code and installation files. A checkout includes the built files so `./install.sh` works without Node or Sass. Use `make check-css` to compare them with the theme sources, or `node tools/build-theme.ts themes/aero /tmp/aero-package --setup-layout aero` to inspect Aero's outputs separately.

## Editing GTK, Plasma, and KWin widgets

Classic GTK widget sources live in `themes/classic/`. Edit `widgets/button/style.scss` for push buttons, `widgets/titlebar/caption-button/style.scss` for window buttons, and `apps/thunar/widgets/toolbar/style.scss` for the Thunar toolbar used by the 2000 and 2001 looks. The Thunar selectors are scoped with `.thunar`. Shared ring geometry lives in `shared/_bevel.scss`.

Each component starts with `style.scss`. An optional sibling `gtk3.scss` or `gtk4.scss` adds rules after the shared style for that toolkit. Styles can import `@use "theme:gtk"` for the target GTK major version (`gtk.$version`), 120 DPI geometry (`gtk.$large`), and the GTK 3 caption artwork variant (`gtk.$scaled-art`).

Edit `themes/<look>/apps/plasmashell/widgets/menu/style.scss` for the Classic, Luna, or Aero Plasma context menu. This widget uses Qt stylesheet selectors such as `QMenu::item:selected`. An optional `qt.scss` adds rules after `style.scss`. Setup applies the compiled QSS to plasmashell and resolves the installed image paths.

The Plasma taskbar separator uses `widgets/taskbar-separator/style.scss` in the Classic and Luna theme folders. In Classic, `$line-height` and `$grip-height` size the etched rail and handle when drawn by QML. Luna uses `$dot-count`, `$dot-size`, and `$dot-pitch` for the dotted handle. Both use `$highlight` and `$shadow`. Setup installs the generated `SeparatorStyle.qml` beside each applet component.

The KWin Alt+Tab switcher reads its colors, caption font, and grid dimensions from `themes/<look>/widgets/window-switcher/style.scss` for Classic, Luna, and Aero. Classic and Aero also expose the live-preview inset. Aero defines its glass gradient and selection border there. The Classic desktop's configured face color still takes precedence. For example, set `$icon-size: 24px` to shrink icons inside their cells, or `$per-row: 5` to wrap after five windows. The compiler emits `SwitcherStyle.qml`, which Setup installs alongside the switcher. Dimensions use whole pixels and the column count is a positive, unitless integer.

With Node 22.18+ and `npm ci`, run `npm run build:css` after edits. The build updates the GTK sheets in `config/gtk/css/` and the three QSS files used by Setup in `runtime/data/` and `runtime/aero/plasma-style/`. Commit generated files alongside their SCSS. Run `make check-css` to type-check the compiler, test overrides, and compare a clean build with the checked-in sheets. To compile the supported widgets from another input folder, run `node tools/build-theme.ts INPUT_THEME EMPTY_OUTPUT_DIR`. This writes GTK sheets and, when the menu folder is present, `plasmashell-menus.qss`. For GTK 4 at 120 DPI, the compiler combines the supplied control folders into `controls-gtk4-120.css` in cascade order. For example, edit `widgets/scrollbar/style.scss` for the scrollbar or `widgets/table/style.scss` for table headings and cells.

Setup reads the compiled sheet. SCSS defines the geometry and interaction states. Python selects the sheet for the toolkit and DPI and supplies the palette-specific SVGs. Installing a theme or changing it in Control Panel requires no Sass installation.

## Linting and formatting

`make check` verifies formatting and lints every source file without changing anything; CI runs it. `make format` rewrites the files into the house style.

| Files                               | Tools                                                                                                  |
| ----------------------------------- | ------------------------------------------------------------------------------------------------------ |
| Python, including `bin/chicago95-*` | ruff (settings in `pyproject.toml`, line length 120)                                                   |
| Shell                               | shfmt and shellcheck                                                                                   |
| QML                                 | qmlformat and qmllint, from `pyside6-*`                                                                |
| JS                                  | eslint with `@re-cinq/eslint-plugin-re-lint` (it also adds blank lines for readability), then prettier |
| JSON, YAML, CSS, Markdown           | prettier, run through `npx`                                                                            |
| XML, `.desktop`                     | xmllint, desktop-file-validate                                                                         |

`pip install --user -r requirements-dev.txt` brings ruff, shellcheck and shfmt, and `npm ci` the JavaScript tooling (`make` does that itself). A tool that is missing is skipped locally and is an error in CI. Formatting tools skip SVG files. The KDE-derived `lockscreen/` and `data/qml/` QML is formatted but not linted, and qmllint only gates on every message when the Plasma QML modules are installed.

### SVG artwork

Theme artwork uses editable lines, curves, basic shapes, repeating patterns and fitted gradients. Apply this rule to every theme and to artwork produced during installation. Give a continuous edge one stroke and colour wherever the reference shows a uniform edge. Keep reference captures and photographs in their native bitmap formats. Run `python3 -m pytest tests/test_theme_svg_art.py` to render every shipped SVG at 100%, 150% and 200%. The per-theme visual suites compare individual controls and animation states with their original references.

## Tests

```
pip install --user -r requirements-dev.txt
python3 -m pytest tests
```

The desktop tests (`tests/test_plasma_*_reference.py`) run Setup into a throwaway home and compare the real KWin
and plasmashell against the originals' screenshots; they need KWin, plasmashell, spectacle, Xwayland and the MS W98
UI font, and are skipped without them. [docs/testing.md](docs/testing.md) covers the rest: the reference
comparisons, the login, boot and power-flow rehearsals, the showcase images and the cross-toolkit consistency
checks.

Run `python3 -m pytest tests/visual/parity.py -q` for the folder-driven Windows reference suite. It regenerates
the registered scenes, checks exact pixels, and reports missing coverage. [Pixel parity workflow](docs/testing.md#folder-driven-pixel-parity)

## Clippy

The Office Assistant plays the original sprite atlas by default. Artwork reconstruction and Blender authoring
now live in the sibling `clippy-upscale` workspace; [docs/clippy.md](docs/clippy.md) describes the split.

## Credits

Chicago95 by grassmunk and contributors (GPL-3.0) for the theme, icons,
cursors, sounds, Plymouth and SDDM themes. React Plus as the starting copy
for the Plasma style. ClippyJS for the Office Assistant sprite data.
Nullsoft's Winamp 2.91 base skin, played by qmmp. XScreenSaver by Jamie
Zawinski. The Windows 98, Plus! 98 and Windows 2000 (remastered) sound
schemes are Microsoft's; they are converted to Ogg for the sound themes.

## Licence

GPL-3.0, matching Chicago95, whose artwork the generated files derive from.
See `LICENSE`.
