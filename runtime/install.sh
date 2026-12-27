#!/usr/bin/env bash
# shellcheck disable=SC2034,SC2030,SC2031 # the dry run that counts the steps runs in a subshell on purpose
# Chicago95 for Plasma: Setup.
#
#   ./install.sh                 interactive, Chicago95 Setup look
#   ./install.sh --gui           graphical wizard with component and option previews
#   ./install.sh --yes           every default component, no questions
#   ./install.sh --components base,look,taskbar,startmenu
#   ./install.sh --yes --components=icons --icons=windows7
#   ./install.sh --dry-run       show what would change, touch nothing
#   ./install.sh --plain         no full-screen UI (logs, CI, screen readers)
#   ./install.sh --yes --apply=pointer,panel   set changed choices without copying a component again
#                                (the Control Panel's Apply, through lib/chicago95apply.py)
#   Options (asked interactively, or given as flags):
#     --screen=2560x1440@1.5  --panel=28  --explorer=thunar|dolphin  --saver=maze
#     --idle=5  --cursor=48  --clippy=yes|no  --quick-launch=yes|no|auto  --task-grouping=always|full|never|auto  --font="MS W98 UI"  --font-scope=everywhere|desktop|none
#     --font-smoothing=yes|no  opt in to smoother theme text
#     --windows-text=yes|no  opt in to Windows 7's coloured text, through a library every program loads
#     --start-text=Start  --start-logo=flag|penguin|/path/to/image  --banner-text=Chicago95
#     --look=1995|1998|2000|2001|luna|aero|"active;inactive;banner background;banner text"  (colours: #RRGGBB, a,b = gradient)
#     --decoration=classic|luna|aero  --widget-style=classic|luna|aero  --taskbar-style=classic|luna|aero  (each overrides the look's choice)
#     --control-panel-style=auto|classic|luna|aero  (auto follows the widget style)
#     --wobbly=blurred|yes|no  bending windows with live blur, ordinary wobble, or off
#     --start-menu-style=1995|1998|2000|2001|luna|aero
#     --login-style=classic|2000|luna|aero  --boot-style=classic|2000|luna|vista|7|8|8.1|10|11  --icons=chicago95|se98|classicos2000|windowsxp|windows7
#     --sounds=Chicago95|Windows98|Windows2000|WindowsXP|Windows7|Plus98-Jungle|...  (data/sound-themes/)
#     --branding=distro|windows  name the screens after this computer's distribution (detected) or keep the look's Windows names
#     --settings=FILE  choices saved by the Control Panel (KEY=value lines), applied over the defaults
#     --task-button-width=160  longest a task button on the taskbar may be, in pixels
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
for ((i = 1; i <= $#; i++)); do
  if [ "${!i}" = --gui ]; then
    exec python3 "$REPO/installer/wizard.py" "${@:1:i-1}" "${@:i+1}"
  fi
done
SETUP_YES=0
SETUP_DRY_RUN=0
UI_MODE=screen
WANTED=""
APPLY=""
SETUP_LOG="${SETUP_LOG:-${TMPDIR:-/tmp}/chicago95-setup-$(date +%Y%m%d-%H%M%S).log}" # the Control Panel's Apply shares its own

for arg in "$@"; do
  case "$arg" in
  --yes | -y) SETUP_YES=1 ;;
  --dry-run) SETUP_DRY_RUN=1 ;;
  --plain) UI_MODE=plain ;;
  --components=*) WANTED="${arg#*=}" ;;
  --components) ;; # value follows
  --apply=*) APPLY="${arg#*=}" ;;
  --screen=*) OPT_SCREEN="${arg#*=}" ;;
  --panel=*) OPT_PANEL="${arg#*=}" ;;
  --explorer=*) OPT_EXPLORER="${arg#*=}" ;;
  --saver=*) OPT_SAVER="${arg#*=}" ;;
  --idle=*) OPT_IDLE="${arg#*=}" ;;
  --cursor=*) OPT_CURSOR="${arg#*=}" ;;
  --clippy=*) OPT_CLIPPY="${arg#*=}" ;;
  --quick-launch=*) OPT_QUICK_LAUNCH="${arg#*=}" ;;
  --task-grouping=*) OPT_TASK_GROUPING="${arg#*=}" ;;
  --font=*) OPT_FONT="${arg#*=}" ;;
  --font-scope=*) OPT_FONT_SCOPE="${arg#*=}" ;;
  --font-smoothing=yes | --font-smoothing=no) OPT_FONT_SMOOTHING="${arg#*=}" ;;
  --font-smoothing=*)
    echo "Expected --font-smoothing=yes or no" >&2
    exit 2
    ;;
  --windows-text=yes | --windows-text=no) OPT_WINDOWS_TEXT="${arg#*=}" ;;
  --windows-text=*)
    echo "Expected --windows-text=yes or no" >&2
    exit 2
    ;;
  --start-text=*) OPT_START_TEXT="${arg#*=}" ;;
  --start-logo=*) OPT_START_LOGO="${arg#*=}" ;;
  --banner-text=*) OPT_BANNER_TEXT="${arg#*=}" ;;
  --look=*) OPT_LOOK="${arg#*=}" ;;
  --wobbly=blurred | --wobbly=yes | --wobbly=no) OPT_WOBBLY="${arg#*=}" ;;
  --wobbly=*)
    echo "Expected --wobbly=blurred, yes or no" >&2
    exit 2
    ;;
  --icons=*) OPT_ICONS="${arg#*=}" ;;
  --decoration=*) OPT_DECORATION="${arg#*=}" ;;
  --control-panel-style=auto | --control-panel-style=classic | --control-panel-style=luna | --control-panel-style=aero) OPT_CONTROL_PANEL_STYLE="${arg#*=}" ;;
  --control-panel-style=*)
    echo "Expected --control-panel-style=auto, classic, luna or aero" >&2
    exit 2
    ;;
  --widget-style=*) OPT_WIDGET_STYLE="${arg#*=}" ;;
  --taskbar-style=*) OPT_TASKBAR_STYLE="${arg#*=}" ;;
  --start-menu-style=*) OPT_START_MENU_STYLE="${arg#*=}" ;;
  --login-style=*) OPT_LOGIN_STYLE="${arg#*=}" ;;
  --boot-style=*) OPT_BOOT_STYLE="${arg#*=}" ;;
  --sounds=*) OPT_SOUNDS="${arg#*=}" ;;
  --settings=*) OPT_SETTINGS="${arg#*=}" ;;
  --branding=*) OPT_BRANDING="${arg#*=}" ;;
  --task-button-width=*) OPT_TASK_BUTTON_WIDTH="${arg#*=}" ;;
  --help | -h)
    sed -n '2,19p' "$0"
    exit 0
    ;;
  *) [ -z "$WANTED" ] && [[ "$arg" != --* ]] && WANTED="$arg" ;;
  esac
done

. "$REPO/setup/ui.sh"
. "$REPO/setup/detect.sh"
. "$REPO/setup/steps.sh"

ui_init "$UI_MODE"
ui_set_steps "Collecting information about your computer" "Selecting components" "Copying files" "Finishing Setup"

# Shows the reason on the Setup screen, then leaves it in the terminal once the screen is gone.
setup_abort() {
  ui_message "Setup cannot continue" "$@"
  ui_restore
  [ "$UI_PLAIN" = 1 ] || printf '%s\n' "Setup cannot continue." "$@" >&2
  exit 1
}

ui_intro

if [ -s "$MANIFEST" ] && [ "$SETUP_DRY_RUN" = 0 ]; then
  ui_card "Chicago95 is already installed" \
    "Setup found an earlier installation on this computer." "" \
    "  1. Reinstall: copy the files again. Your original files, saved the first" \
    "     time Setup ran, stay saved, so uninstalling still brings them back." \
    "  2. Uninstall: remove Chicago95 and restore your original files." \
    "  3. Exit Setup without changing anything."
  case "$(ui_ask "Type 1, 2 or 3 and press ENTER" 1)" in
  2)
    ui_restore
    exec "$REPO/uninstall.sh"
    ;;
  3)
    ui_restore
    exit 0
    ;;
  esac
fi

# choose_text <title> <question> <current> <suggestion>...   prints the chosen text; the last entry
# is always "Your own text", which asks for it on the same screen.
choose_text() {
  local title="$1" question="$2" current="$3" index choice
  shift 3
  local suggestions=("$@") marked=$(($# + 1))
  for index in "${!suggestions[@]}"; do [ "${suggestions[$index]//%h/$(hostname)}" = "${current//%h/$(hostname)}" ] && marked=$((index + 1)); done
  choice=$(ui_choose "$title" "$question" "$marked" "${suggestions[@]//%h/$(hostname)}" "Your own text")
  if [ "$choice" -le $# ]; then printf '%s' "${suggestions[$((choice - 1))]}"; else ui_ask "Text" "${current//%h/$(hostname)}"; fi
}

# choose_image <title> <question> <current> <name|label>...   prints a bundled image's name or the path of the
# user's file; the last entry is always "Your own image", which asks for the file until it exists.
choose_image() {
  local title="$1" question="$2" current="$3" index choice path
  shift 3
  local names=() labels=() marked=$(($# + 1))
  for index in $(seq 1 $#); do
    names+=("${!index%%|*}")
    labels+=("${!index#*|}")
  done
  for index in "${!names[@]}"; do [ "${names[$index]}" = "$current" ] && marked=$((index + 1)); done
  choice=$(ui_choose "$title" "$question" "$marked" "${labels[@]}" "Your own image (PNG or SVG)")
  if [ "$choice" -le $# ]; then
    printf '%s' "${names[$((choice - 1))]}"
    return
  fi
  [ "${SETUP_YES:-0}" = 1 ] && [ ! -f "${current/#\~/$HOME}" ] && {
    printf '%s' "${names[0]}"
    return
  }
  until [ -f "${path:-}" ]; do
    path=$(ui_ask "Full path of the image file" "$current")
    path=${path/#\~/$HOME}
  done
  printf '%s' "$path"
}

# Brand the screens as the running distribution (its name, edition, company and logos) or as the look's Windows.
# Asked once: a saved choice stays unless --look applies a look's Windows names again.
choose_distro_branding() {
  local name
  name=$(detected_distro_name)
  if [ -z "$name" ]; then
    SETUP_BRANDING=windows
    return 0
  fi
  case $(ui_choose "Branding" "Which system should the Start menu, the log on, boot and Shut Down screens name?" 1 \
    "$name (this computer)" "Windows, as the look had it") in
  1) SETUP_BRANDING=distro ;;
  *) SETUP_BRANDING=windows ;;
  esac
}

choose_start_menu() {
  [ -n "${OPT_START_TEXT:-}" ] || SETUP_START_TEXT=$(choose_text "Start button text" "What should the Start button say?" \
    "$SETUP_START_TEXT" "Start" "Linux")
  [ -n "${OPT_START_LOGO:-}" ] || SETUP_START_LOGO=$(choose_image "Start button logo" \
    "Which logo should the Start button show?\nIt is copied to ~/.local/share/chicago95/start-logo (keeping its extension);\nreplace that file and log out to change the logo later." \
    "$SETUP_START_LOGO" "flag|Classic flag" "xp|Windows XP flag" "penguin|Penguin")
  [ -n "${OPT_BANNER_TEXT:-}" ] || SETUP_BANNER_TEXT=$(choose_text "Start menu banner" "What should the strip along the Start menu say?" \
    "$SETUP_BANNER_TEXT" "Chicago95" "Linux")
  return 0
}

# Texts and pictures of the login and loading screens; one gate first, so ENTER keeps every default.
choose_branding() {
  local choice
  choice=$(ui_choose "Login and loading screen texts" "The login and loading screens show a logo, an edition, a tagline and a few lines of text." 1 \
    "Keep the default texts and pictures" "Customize them (one short question each)")
  [ "$choice" = 2 ] || return 0
  SETUP_LOGIN_TITLE=$(choose_text "Login title bar" "What should the login window's title say?" "$SETUP_LOGIN_TITLE" \
    "Log On to %h" "Welcome to %h")
  if [ "$SETUP_LOGIN_STYLE" = classic ]; then
    SETUP_LOGIN_MESSAGE=$(choose_text "Login message" "What should the line above the fields say?" "$SETUP_LOGIN_MESSAGE" \
      "Type a user name and password to log on." "Welcome. Please log on.")
    SETUP_LOGIN_ICON=$(choose_image "Login picture" "Which picture should sit beside the fields?" "$SETUP_LOGIN_ICON" \
      "keys|Keys" "padlock|Padlock")
  else
    SETUP_LOGIN_LOGO=$(choose_image "Login and loading logo" "Which logo should the login and loading screens show?" "$SETUP_LOGIN_LOGO" \
      "start|Same as the Start button" "win2k-flag|Windows 2000 flag" \
      "waving-flag|Waving flag (downloaded from Wikimedia Commons)" \
      "flag|Classic flag" "xp|Windows XP flag" "penguin|Penguin")
    SETUP_EDITION=$(choose_text "Edition" "Which edition should follow the name?" "$SETUP_EDITION" \
      "Professional" "Home Edition" "Workstation")
    SETUP_COMPANY=$(choose_text "Company" "Which company should stand above the name (and top right, without a logo)?" \
      "$SETUP_COMPANY" "KDE" "Linux")
    SETUP_COMPANY_LOGO=$(choose_image "Company logo" "What should the top-right corner of the login and loading screens show?" \
      "$SETUP_COMPANY_LOGO" "text|The company's name in heavy italics")
    SETUP_TAGLINE=$(choose_text "Tagline" "What should the small line under the edition say?" "$SETUP_TAGLINE" \
      "Built on Linux Technology" "Built on KDE Plasma")
  fi
  if [ "$SETUP_BOOT_STYLE" = classic ]; then
    SETUP_SPLASH_IMAGE=$(choose_image "Loading screen picture" "Which picture should fill the screen while Plasma loads?" \
      "$SETUP_SPLASH_IMAGE" "classic|Chicago95 picture")
  else
    SETUP_LOADING_TEXT=$(choose_text "Loading text" "What should stand beside the progress bar?" "$SETUP_LOADING_TEXT" \
      "Starting up..." "Loading Plasma...")
    SETUP_LOADING_FOOTER=$(choose_text "Loading screen footer" "What should the bottom line of the loading screen say?" \
      "$SETUP_LOADING_FOOTER" "Chicago95 for KDE Plasma" "Welcome to %h")
  fi
  return 0
}

valid_colors() { [[ "$1" =~ ^#[0-9A-Fa-f]{6}(,#[0-9A-Fa-f]{6})?$ ]]; }

ask_colors() { # ask_colors <prompt> <current>   repeats until the answer is one or two #RRGGBB colours
  local answer
  until valid_colors "${answer:-}"; do answer=$(ui_ask "$1" "$2"); done
  printf '%s' "$answer"
}

choose_sounds() {
  local themes=(Chicago95) names=("Chicago95 (Windows 95)") theme choice
  for theme in Windows98 Windows2000 WindowsXP "$REPO"/data/sound-themes/Plus98-*/; do
    theme=${theme%/}
    theme=${theme##*/}
    themes+=("$theme")
    names+=("$(sed -n 's/^Name=//p' "$REPO/data/sound-themes/$theme/index.theme")")
  done
  themes+=(Windows7)
  names+=("Windows 7")
  local marked=1 index
  for index in "${!themes[@]}"; do [ "${themes[$index]}" = "${SETUP_SOUND_THEME:-}" ] && marked=$((index + 1)); done
  choice=$(ui_choose "Sounds" "Which sound scheme should play for log on, log off, errors and windows?" "$marked" "${names[@]}")
  SETUP_SOUND_THEME=${themes[$((choice - 1))]}
  return 0
}

choose_look() {
  local choice marked=1
  case "${SETUP_LOOK:-}" in 1998) marked=2 ;; 2000) marked=3 ;; 2001) marked=4 ;; luna) marked=5 ;; aero) marked=6 ;; custom) marked=7 ;; esac
  local themes=(1995 1998 2000 2001 luna aero) options=(
    "1995: solid navy title bars, grey banner"
    "1998: navy-to-blue title bars, navy banner with a blue glow, taller menu rows"
    "2000: warm grey windows, navy-to-light-blue title bars, black-to-blue banner"
    "Windows XP Classic: the 2000 windows with the Windows XP Start menu"
    "Windows XP: Luna window frames, controls, taskbar and Start menu"
    "Windows 7: Aero glass frames, widgets, superbar, Start menu, icons and sign-in screen"
    "Your own colours"
  )
  if [ "$SETUP_YES" = 0 ] && [ -n "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ] && command -v xdg-open >/dev/null; then
    options+=("Preview desktop themes…")
  fi
  while :; do
    choice=$(ui_choose "Look" "Which desktop theme should Setup apply?" "$marked" "${options[@]}")
    [ "$choice" = 8 ] || break
    choice=$(ui_choose "Preview desktop theme" "Open a desktop preview in your image viewer." 1 "${options[@]:0:6}" "Back")
    if [ "$choice" -le 6 ]; then
      xdg-open "$REPO/data/control-panel/theme-previews/${themes[$((choice - 1))]}.jpg" >/dev/null 2>&1 ||
        ui_message "Preview unavailable" "The desktop image viewer could not open this preview."
    fi
  done
  [ "$choice" = "$marked" ] && [ -n "${SETUP_LOOK:-}" ] && return 0 # the remembered look keeps its saved colours
  case "$choice" in
  1) apply_look 1995 ;;
  2) apply_look 1998 ;;
  3) apply_look 2000 ;;
  4) apply_look 2001 ;;
  5) apply_look luna ;;
  6) apply_look aero ;;
  7)
    SETUP_LOOK=custom
    ui_card "Your own colours" "Type a colour as #RRGGBB, or two separated by a comma for a gradient" \
      "(left to right on title bars, top to bottom on the banner). ENTER keeps the shown value." >/dev/tty
    SETUP_TITLE_ACTIVE=$(ask_colors "Active title bar" "$SETUP_TITLE_ACTIVE")
    SETUP_TITLE_INACTIVE=$(ask_colors "Inactive title bar" "$SETUP_TITLE_INACTIVE")
    SETUP_BANNER_BG=$(ask_colors "Start menu banner background" "$SETUP_BANNER_BG")
    SETUP_BANNER_FG=$(ask_colors "Start menu banner text" "$SETUP_BANNER_FG")
    ;;
  esac
  return 0
}

login_style_description() {
  case "$1" in
  classic) echo "Classic (1995/1998): key dialog on teal, picture while loading" ;;
  2000) echo "2000: your logo and banner text on white, progress bar while loading" ;;
  aero) echo "Windows 7: blue sign-in screen with a centered account tile" ;;
  luna) echo "Windows XP: blue welcome screen with user tiles, scrolling bar while loading" ;;
  esac
}

# "P1"/"P2"/"P3" open the real login screen in test mode with that style; close it with Alt+F4.
choose_login_style() {
  local styles=(classic 2000 luna aero) answer index greeter
  greeter=$(command -v sddm-greeter-qt6 || command -v sddm-greeter || true)
  while :; do
    local lines=("How should the login and loading screens look?" "")
    for index in "${!styles[@]}"; do
      lines+=("$(printf '  %d. [%s] %s' $((index + 1)) "$([ "${styles[$index]}" = "$SETUP_LOGIN_STYLE" ] && echo X || echo ' ')" \
        "$(login_style_description "${styles[$index]}")")")
    done
    lines+=("")
    [ -n "$greeter" ] && lines+=("Type P and a number (P2) to preview it full screen; close the preview with Escape.")
    lines+=("Type a number to choose it, or press ENTER to keep the marked one.")
    ui_card "Login and loading screens" "${lines[@]}"
    answer=$(ui_ask "Choice" "")
    case "$answer" in
    "") break ;;
    [Pp][1234]) [ -n "$greeter" ] && preview_login "$greeter" "${styles[$((${answer#?} - 1))]}" ;;
    [1234]) SETUP_LOGIN_STYLE=${styles[$((answer - 1))]} ;;
    esac
  done
  return 0
}

preview_login() { # preview_login <greeter> <style>   the theme from the repo, styled as Setup would install it
  local preview
  preview=$(mktemp -d)
  cp -r "$SDDM_THEME_SRC/." "$preview/"
  [ -f "$SDDM_FONT" ] && cp "$SDDM_FONT" "$preview/"
  cp "$(start_logo_source)" "$preview/brand-logo.$(start_logo_source | sed 's/.*\.//')"
  SETUP_LOGIN_STYLE=$2 sddm_theme_conf >"$preview/theme.conf"
  printf 'closeOnEscape=true\n' >>"$preview/theme.conf"
  ui_shell "$1" --test-mode --theme "$preview" 2>/dev/null
  rm -rf "$preview"
}

choose_font_scope() {
  ui_card "Where should the classic font be used?" \
    "The Start menu, notifications, Clippy, the Shut Down dialog and the login screen" \
    "always use ${SETUP_FONT:-MS W98 UI}. For everything else:" "" \
    "  1. Everywhere: all programs, including Firefox's menus and web pages that" \
    "     ask for the system font." \
    "  2. Desktop only: window title bars. Programs and web pages keep your font." \
    "  3. Nowhere: Setup leaves your font settings alone."
  local marked=1
  case "${SETUP_FONT_SCOPE:-}" in desktop) marked=2 ;; none) marked=3 ;; esac
  case "$(ui_ask "Type 1, 2 or 3 and press ENTER" "$marked")" in
  2) SETUP_FONT_SCOPE=desktop ;;
  3) SETUP_FONT_SCOPE=none ;;
  *) SETUP_FONT_SCOPE=everywhere ;;
  esac
}

# Lists the installed savers; "P" and a number previews one full screen with the real screensaver.
choose_screensaver() {
  local names=() labels=() name label answer index lock_minutes
  while IFS=$'\t' read -r name label; do
    names+=("$name")
    labels+=("$label")
  done \
    < <(python3 "$REPO/bin/chicago95-screensaver" --list 2>/dev/null)
  [ ${#names[@]} -gt 0 ] || return 0
  lock_minutes=$(kreadconfig6 --file kscreenlockerrc --group Daemon --key Timeout 2>/dev/null)
  lock_minutes=${lock_minutes:-5}
  while :; do
    local lines=("It starts after ${SETUP_IDLE_MIN:-5} minutes without input; your screen locks after $lock_minutes." "")
    for index in "${!names[@]}"; do
      lines+=("$(printf '  %d. [%s] %s' $((index + 1)) "$([ "${names[$index]}" = "$SETUP_SAVER" ] && echo X || echo ' ')" "${labels[$index]}")")
    done
    lines+=("" "Type a number to choose it. Type P and a number (P2) to preview it;"
      "a key or a mouse movement ends the preview. ENTER on an empty line goes on.")
    ui_card "Choose a screensaver" "${lines[@]}"
    answer=$(ui_ask "Choice" "")
    case "$answer" in
    "") break ;;
    [Pp][0-9]*)
      index=$((${answer#?} - 1))
      [ "$index" -ge 0 ] && [ "$index" -lt ${#names[@]} ] && ui_shell python3 "$REPO/bin/chicago95-screensaver" --hack "${names[$index]}"
      ;;
    *[!0-9]*) ;;
    *)
      index=$((answer - 1))
      [ "$index" -ge 0 ] && [ "$index" -lt ${#names[@]} ] && SETUP_SAVER=${names[$index]}
      ;;
    esac
  done
  [ "$SETUP_IDLE_MIN" -lt "$lock_minutes" ] || ui_message "The lock screen comes first" \
    "Your screen locks after $lock_minutes minutes, before the screensaver's ${SETUP_IDLE_MIN} minutes," \
    "so you will not see it. Lower the screensaver time in Setup's options, or raise the" \
    "lock time in System Settings > Screen Locking."
  return 0
}

# ---- 1. collect -------------------------------------------------------------
ui_step_start 0
detect_all
ui_message "Welcome to Setup" \
  "Setup prepares Chicago95 for KDE Plasma on this computer." "" \
  "$(detect_summary | sed -n 1p)" "$(detect_summary | sed -n 2p)" "$(detect_summary | sed -n 3p)" \
  "$(detect_summary | sed -n 4p)" "$(detect_summary | sed -n 5p)" "$(detect_summary | sed -n 6p)" \
  "$(detect_summary | sed -n 7p)" "$(detect_summary | sed -n 8p)" "" \
  "Setup log: $SETUP_LOG"

if [ -z "$SETUP_PLASMA_VERSION" ] && [ "$SETUP_DRY_RUN" = 1 ]; then
  ui_message "KDE Plasma not found" "This is a KDE Plasma 6 theme; you are running $SETUP_DESKTOP." \
    "The dry run continues so you can see what Setup would do." "" \
    "To install Plasma:" "   $(detect_plasma_hint)"
elif [ -z "$SETUP_PLASMA_VERSION" ]; then
  setup_abort "This is a KDE Plasma 6 theme, and Plasma is not installed." \
    "You are running $SETUP_DESKTOP." "" \
    "1. Install Plasma:" "      $(detect_plasma_hint)" \
    "2. Log out, pick \"Plasma\" on the login screen, and run ./install.sh again." "" \
    "To preview the changes without Plasma: ./install.sh --dry-run"
elif [ "${SETUP_PLASMA_MAJOR:-0}" -lt 6 ]; then
  setup_abort "Plasma $SETUP_PLASMA_VERSION found; Plasma 6 is required."
elif [ "$SETUP_IN_PLASMA" = 0 ]; then
  ui_message "Not in a Plasma session" "Plasma $SETUP_PLASMA_VERSION is installed, but you are running $SETUP_DESKTOP." \
    "Setup installs the files now; you will see them the next time you log into Plasma."
fi
SETUP_HAS_FONT_TOOLS=1
if ! font_tools_available; then
  detect_font_install_command
  if [ "$SETUP_DRY_RUN" = 0 ] && [ ${#FONT_INSTALL_CMD[@]} -gt 0 ] &&
    ui_sudo "Setup uses fontTools and Pillow to prepare desktop fonts." "${FONT_INSTALL_CMD[*]}"; then
    "${FONT_INSTALL_CMD[@]}" || true
  fi
  if ! font_tools_available; then
    SETUP_HAS_FONT_TOOLS=0
    ui_message "Font preparation skipped" "Setup will use the available fonts. Custom font generation and spacing repairs require Python fontTools and Pillow."
  fi
fi
# Prerequisites: shown every run, with an offer to install the missing packages.
detect_install_command
mapfile -t prerequisites < <(detect_prerequisites)
if ! detect_packages_missing; then
  ui_message "Checking prerequisites" "${prerequisites[@]}"
elif [ ${#SETUP_INSTALL_CMD[@]} -eq 0 ] || [ "$SETUP_DRY_RUN" = 1 ] || [ "$SETUP_YES" = 1 ]; then
  ui_message "Checking prerequisites" "${prerequisites[@]}" "" "Install command:" "   $(detect_install_hint)" \
    "Components whose prerequisites are missing are skipped."
else
  ui_card "Checking prerequisites" "${prerequisites[@]}" "" "Install command:" "   $(detect_install_hint)"
  if ui_confirm "Install the missing packages now? (no = skip those components)"; then
    if ui_sudo "To install the missing programs, Setup must use the system package manager." "${SETUP_INSTALL_CMD[*]}"; then
      ui_shell "${SETUP_INSTALL_CMD[@]}" || install_failed=1
    else
      install_failed=1
    fi
    detect_paths
    detect_python
    mapfile -t prerequisites < <(detect_prerequisites)
    ui_message "Checking prerequisites" "${prerequisites[@]}" "" \
      "$([ "${install_failed:-0}" = 1 ] && echo "The install command failed; components still missing prerequisites are skipped.")"
  fi
fi
detect_summary >>"$SETUP_LOG"
ui_step_done 0

# ---- 2. components ----------------------------------------------------------
ui_step_start 1
py_ok=1
[ -n "$SETUP_PY_MISSING" ] && py_ok=0
# Earlier runs' choices and components are this run's defaults; flags and the screens still change them.
# The default look sits underneath them; a --look flag replaces every value the look owns.
SAVED_SETTINGS=~/.config/chicago95/setup.conf
if [ -z "${OPT_LOOK:-}" ]; then
  apply_look 1995
  SETUP_ANIM_MINIMIZE='' SETUP_ANIM_MAXIMIZE='' # unchosen: the animations table decides
fi
previous_look=
[ ! -f "$SAVED_SETTINGS" ] || previous_look=$(sed -n 's/^LOOK=//p' "$SAVED_SETTINGS" | tail -1)
[ ! -f "$SAVED_SETTINGS" ] || load_settings "$SAVED_SETTINGS"
[ -z "${OPT_LOOK:-}" ] || apply_look "$OPT_LOOK"
[ -n "${OPT_LOOK:-}" ] || choose_look
# An explicit XP preset restores its taskbar defaults. The options below and
# an explicit settings file can still supply a custom panel or previews.
if [ "${OPT_LOOK:-}" = luna ]; then
  unset SETUP_PANEL
  SETUP_TASK_BUTTON_WIDTH=0
  SETUP_PREVIEW_SIZE=off
fi
remembered() { # remembered <component> <default>   1 when an earlier run installed it, 0 when it was left out
  if [ "$1" = look ] && { [ "$SETUP_YES" = 0 ] || [ -n "${OPT_LOOK:-}" ] || [ "$SETUP_LOOK" != "$previous_look" ]; }; then
    echo 1
    return
  fi
  [ -n "${SETUP_COMPONENTS:-}" ] && [ "$2" = 1 ] || {
    echo "$2"
    return
  }
  [[ " $SETUP_COMPONENTS " == *" $1 "* ]] && echo 1 || echo 0
}
if [ -n "$APPLY" ]; then
  COMPONENTS=""
elif [ -n "$WANTED" ]; then
  COMPONENTS=$(printf '%s' "$WANTED" | tr ',' ' ')
else
  COMPONENTS=$(ui_pick_components \
    "base:Chicago95 base files (GTK, cursors, sounds and fallback icons):$(remembered base 1)" \
    "look:Apply desktop look (caption buttons, icon theme, Plasma style, colours and widgets):$(remembered look 1)" \
    "animations:Animations (windows, menus, notifications, taskbar):$(remembered animations 1)" \
    "taskbar:Taskbar (Start button, Quick Launch, task buttons, tray, clock):$(remembered taskbar 1)" \
    "startmenu:Start menu and Shut Down dialog:$(remembered startmenu $py_ok)" \
    "notifications:Chicago95 notifications:$(remembered notifications $py_ok)" \
    "clippy:Office Assistant:$(remembered clippy $py_ok)" \
    "extras:System Properties, Device Manager, Dial-Up Networking, login chime:$(remembered extras $py_ok)" \
    "controlpanel:Control Panel (change every choice later):$(remembered controlpanel $py_ok)" \
    "sounds:Sound scheme (Windows 98, Plus! 98, Windows 2000):$(remembered sounds 1)" \
    "background:Desktop background (colour, pattern or picture):$(remembered background 1)" \
    "desktop:Desktop icons (My Computer, Network Neighborhood, Recycle Bin):$(remembered desktop 1)" \
    "switcher:Alt+Tab (the classic icon box, or window previews):$(remembered switcher 1)" \
    "screensaver:Screensaver (XScreenSaver hacks):$(remembered screensaver "$([ -n "$SETUP_HACK_DIR" ] && echo 1 || echo 0)")" \
    "winamp:Winamp (qmmp launch entries and window rule):$(remembered winamp $SETUP_HAS_QMMP)" \
    "explorer:Explorer (Thunar settings, GTK CSS, Dolphin toolbar):$(remembered explorer $SETUP_HAS_THUNAR)" \
    "mouse:Mouse (buttons, double-click and pointer speed):$(remembered mouse 1)" \
    "lockscreen:Lock screen:$(remembered lockscreen 1)" \
    "splash:Splash screen:$(remembered splash 1)" \
    "plymouth:Boot screen (asks for the administrator password):$(remembered plymouth "$(command -v plymouth-set-default-theme >/dev/null && [ "$SETUP_YES" = 0 ] && echo 1 || echo 0)")" \
    "sddm:Login screen (asks for the administrator password):$(remembered sddm "$([ "$SETUP_HAS_SDDM" = 1 ] && [ "$SETUP_YES" = 0 ] && echo 1 || echo 0)")" \
    "firefox:Firefox system colours (user.js):$(remembered firefox "$([ -n "$SETUP_FIREFOX_PROFILE" ] && echo 1 || echo 0)")")
fi
printf 'Components: %s\n' "$COMPONENTS" >>"$SETUP_LOG"

# Values that differ between machines. Flags pre-fill them; the screen lets the user edit.
PANEL_CHOSEN="${OPT_PANEL:-${SETUP_PANEL:-}}"
while IFS='=' read -r name value; do
  case $name in
  screen) [[ "$value" =~ ^([0-9]+)x([0-9]+)@([0-9.]+)$ ]] && {
    if [[ -n "${OPT_SCREEN:-}" || "$value" != "${SETUP_WIDTH}x${SETUP_HEIGHT}@${SETUP_SCALE}" ]]; then
      SETUP_SCREEN_SOURCE=manual
    fi
    SETUP_WIDTH=${BASH_REMATCH[1]}
    SETUP_HEIGHT=${BASH_REMATCH[2]}
    SETUP_SCALE=${BASH_REMATCH[3]}
  } ;;
  panel) SETUP_PANEL=$value ;;
  idle) SETUP_IDLE_MIN=$value ;;
  explorer) SETUP_EXPLORER=$value ;;
  cursor) SETUP_CURSOR=$value ;;
  clippy) SETUP_CLIPPY_AUTOSTART=$value ;;
  quicklaunch) SETUP_QUICK_LAUNCH=$value ;;
  grouping) SETUP_TASK_GROUPING=$value ;;
  smoothing) SETUP_FONT_SMOOTHING=$([ "$value" = yes ] && echo yes || echo no) ;;
  windowstext) SETUP_WINDOWS_TEXT=$([ "$value" = yes ] && echo yes || echo no) ;;
  font) SETUP_FONT=$value ;;
  esac
done < <(ui_pick_options \
  "screen|Screen size and scale (WxH@scale)|${OPT_SCREEN:-${SETUP_WIDTH}x${SETUP_HEIGHT}@${SETUP_SCALE}}" \
  "panel|Taskbar height in pixels (classic is 28)|${OPT_PANEL:-${SETUP_PANEL:-28}}" \
  "explorer|File manager for Explorer (thunar/dolphin)|${OPT_EXPLORER:-${SETUP_EXPLORER:-$([ "$SETUP_HAS_THUNAR" = 1 ] && echo thunar || echo dolphin)}}" \
  "idle|Screensaver after (minutes)|${OPT_IDLE:-${SETUP_IDLE_MIN:-5}}" \
  "cursor|Cursor size (24/32/48)|${OPT_CURSOR:-${SETUP_CURSOR:-$(awk -v s="$SETUP_SCALE" 'BEGIN{print (s>1)?48:32}')}}" \
  "clippy|Office Assistant at login (yes/no)|${OPT_CLIPPY:-${SETUP_CLIPPY_AUTOSTART:-yes}}" \
  "quicklaunch|Quick Launch on the taskbar (yes/no/auto: from the 1998 look on)|${OPT_QUICK_LAUNCH:-${SETUP_QUICK_LAUNCH:-auto}}" \
  "grouping|Group similar taskbar buttons (always/full/never/auto: Windows 7's always)|${OPT_TASK_GROUPING:-${SETUP_TASK_GROUPING:-auto}}" \
  "smoothing|Smooth theme text (yes/no)|${OPT_FONT_SMOOTHING:-${SETUP_FONT_SMOOTHING:-no}}" \
  "windowstext|Windows 7 coloured text, loaded into every program (yes/no)|${OPT_WINDOWS_TEXT:-${SETUP_WINDOWS_TEXT:-no}}" \
  "font|UI font family|${OPT_FONT:-${SETUP_FONT:-MS W98 UI}}")
SETUP_FONT_SCOPE=${OPT_FONT_SCOPE:-${SETUP_FONT_SCOPE:-everywhere}}
[ -n "${OPT_FONT_SCOPE:-}" ] || choose_font_scope
[ -n "${OPT_LOOK:-}${OPT_DECORATION:-}" ] || choose_decoration
[ -n "${OPT_LOOK:-}${OPT_TASKBAR_STYLE:-}" ] || choose_taskbar_style
if [ "$SETUP_YES" = 0 ] && [ -z "${OPT_CONTROL_PANEL_STYLE:-}${OPT_SETTINGS:-}" ] && [[ " $COMPONENTS " == *" look "* ]]; then
  panel_styles=(auto classic luna aero)
  marked=1
  for index in "${!panel_styles[@]}"; do
    [ "${panel_styles[$index]}" = "$SETUP_CONTROL_PANEL_STYLE" ] && marked=$((index + 1))
  done
  choice=$(ui_choose "Control Panel" "Which style should Control Panel use?" "$marked" "Follow desktop theme" "Classic" "Windows XP" "Windows 7")
  SETUP_CONTROL_PANEL_STYLE=${panel_styles[$((choice - 1))]}
fi
SETUP_DECORATION=${OPT_DECORATION:-$SETUP_DECORATION}
SETUP_WIDGET_STYLE=${OPT_WIDGET_STYLE:-$SETUP_WIDGET_STYLE}
SETUP_TASKBAR_STYLE=${OPT_TASKBAR_STYLE:-$SETUP_TASKBAR_STYLE}
SETUP_START_MENU_STYLE=${OPT_START_MENU_STYLE:-$SETUP_START_MENU_STYLE}
if [ -z "${OPT_PANEL:-}" ] && [ "${OPT_LOOK:-}" = aero ] && [ "$SETUP_PANEL" = 28 ]; then
  SETUP_PANEL=$AERO_PANEL_HEIGHT
elif [ -z "$PANEL_CHOSEN" ] && [ "$SETUP_PANEL" = 28 ]; then
  SETUP_PANEL=$(default_panel_height)
fi
[ -z "${OPT_DECORATION:-}${OPT_WIDGET_STYLE:-}${OPT_TASKBAR_STYLE:-}${OPT_START_MENU_STYLE:-}" ] || SETUP_LOOK=custom
LOOK_APPLIED=$([ -n "${OPT_LOOK:-}" ] || [ -z "${SETUP_BRANDING:-}" ] && echo 1 || echo 0)
if [ -n "${OPT_BRANDING:-}" ]; then
  SETUP_BRANDING=$OPT_BRANDING
elif [ -z "${SETUP_BRANDING:-}" ] && [[ " $COMPONENTS " =~ \ (startmenu|taskbar|splash|sddm|plymouth)\  ]]; then
  choose_distro_branding
fi
[ "${SETUP_BRANDING:-}" = distro ] && { [ -n "${OPT_BRANDING:-}" ] || [ "$LOOK_APPLIED" = 1 ]; } && apply_distro_branding
SETUP_START_TEXT=${OPT_START_TEXT:-${SETUP_START_TEXT:-Start}}
SETUP_START_LOGO=${OPT_START_LOGO:-$SETUP_START_LOGO}
SETUP_BANNER_TEXT=${OPT_BANNER_TEXT:-$SETUP_BANNER_TEXT}
[[ " $COMPONENTS " == *" startmenu "* || " $COMPONENTS " == *" taskbar "* ]] && choose_start_menu
SETUP_LOGIN_STYLE=${OPT_LOGIN_STYLE:-$SETUP_LOGIN_STYLE}
[[ " $COMPONENTS " == *" sddm "* || " $COMPONENTS " == *" splash "* ]] && [ -z "${OPT_LOGIN_STYLE:-}" ] && choose_login_style
# An explicit login style historically selects its matching boot style when no
# look or boot override was requested. Preserve that after resetting look defaults.
if [ -n "${OPT_LOGIN_STYLE:-}" ] && [ -z "${OPT_LOOK:-}${OPT_BOOT_STYLE:-}" ]; then
  SETUP_BOOT_STYLE=$OPT_LOGIN_STYLE
  [ "$OPT_LOGIN_STYLE" != aero ] || SETUP_BOOT_STYLE=7
fi
SETUP_BOOT_STYLE=${OPT_BOOT_STYLE:-$SETUP_BOOT_STYLE}
[[ " $COMPONENTS " == *" sddm "* || " $COMPONENTS " == *" splash "* ]] && choose_branding
SETUP_SAVER=${OPT_SAVER:-${SETUP_SAVER:-deepstars}}
[[ " $COMPONENTS " == *" screensaver "* ]] && [ "$py_ok" = 1 ] && choose_screensaver
SETUP_SOUND_THEME=${OPT_SOUNDS:-$SETUP_SOUND_THEME}
[[ " $COMPONENTS " == *" sounds "* ]] && [ -z "${OPT_SOUNDS:-}" ] && choose_sounds
[ -n "${OPT_SETTINGS:-}" ] && load_settings "$OPT_SETTINGS"
if [ -n "${OPT_ICONS:-}" ]; then
  SETUP_ICONS=$OPT_ICONS
  [[ " $COMPONENTS " == *" look "* || " $COMPONENTS " == *" icons "* ]] || COMPONENTS+=" icons"
fi
SETUP_CONTROL_PANEL_STYLE=${OPT_CONTROL_PANEL_STYLE:-$SETUP_CONTROL_PANEL_STYLE}
if [ -n "${OPT_WOBBLY:-}" ]; then
  SETUP_ANIM_WOBBLY=$OPT_WOBBLY
  [[ " $COMPONENTS " == *" animations "* ]] || COMPONENTS+=" animations"
elif [[ " $COMPONENTS " == *" animations "* && "$SETUP_YES" = 0 && -z "${OPT_SETTINGS:-}" ]]; then
  case "$(ui_choose "Wobbly windows" "Choose how windows look while you drag them." 1 \
    "Keep current setting" "Off" "Wobble" "Wobble with live blur (installs the KWin effect if needed)")" in
  2) SETUP_ANIM_WOBBLY=no ;;
  3) SETUP_ANIM_WOBBLY=yes ;;
  4) SETUP_ANIM_WOBBLY=blurred ;;
  esac
fi
[[ " $COMPONENTS " != *" animations "* ]] || ensure_live_blur
[ -n "${OPT_TASK_BUTTON_WIDTH:-}" ] && SETUP_TASK_BUTTON_WIDTH=$OPT_TASK_BUTTON_WIDTH
SETUP_DPI=$(awk -v s="$SETUP_SCALE" 'BEGIN{printf "%d", 96*s + 0.5}')
PANEL_HEIGHT=${SETUP_PANEL:-$(default_panel_height)}
printf 'Options: screen=%sx%s@%s panel=%s explorer=%s saver=%s idle=%s cursor=%s clippy=%s quicklaunch=%s grouping=%s font=%s sounds=%s\n' \
  "$SETUP_WIDTH" "$SETUP_HEIGHT" "$SETUP_SCALE" "$PANEL_HEIGHT" "$SETUP_EXPLORER" "$SETUP_SAVER" "$SETUP_IDLE_MIN" "$SETUP_CURSOR" "$SETUP_CLIPPY_AUTOSTART" "${SETUP_QUICK_LAUNCH:-auto}" "${SETUP_TASK_GROUPING:-auto}" "$SETUP_FONT" "$SETUP_SOUND_THEME" >>"$SETUP_LOG"
ui_step_done 1

if [ -n "$APPLY" ]; then
  ui_step_start 3
  IFS=, read -ra appliers <<<"$APPLY"
  apply_choices "${appliers[@]}"
  ui_step_done 3
  ui_restore
  exit 0
fi

# ---- 3. copy ----------------------------------------------------------------
ui_step_start 2
# The total comes from a silent dry run of the same steps, so the counter matches the lines shown.
COPIED=0
TO_COPY=$(
  SETUP_DRY_RUN=1
  SETUP_LOG=/dev/null
  UI_PLAIN=1
  TO_COPY=0
  {
    fix_font_spaces
    for component in $COMPONENTS; do declare -F "step_$component" >/dev/null && "step_$component"; done
    step_fonts
    step_font_smoothing
    step_windows_text
  } >/dev/null 2>&1
  echo "$COPIED"
)
# A reinstall adds to the manifest instead of replacing it, so uninstall still knows every earlier file.
[ "$SETUP_DRY_RUN" = 1 ] || {
  mkdir -p "$STATE_DIR"
  touch "$MANIFEST"
}
fix_font_spaces
for component in $COMPONENTS; do
  case $component in
  icons) step_icons || setup_abort "Could not apply the selected icon theme." ;;
  base | look | animations | taskbar | startmenu | notifications | clippy | extras | controlpanel | sounds | background | desktop | switcher | screensaver | winamp | explorer | mouse | lockscreen | splash | plymouth | sddm | firefox) "step_$component" ;;
  *) printf 'unknown component: %s\n' "$component" >>"$SETUP_LOG" ;;
  esac
done
step_fonts
step_font_smoothing
step_windows_text
ui_status "All files are copied. Press ENTER for Next."
ui_next
ui_step_done 2

# ---- 4. finish --------------------------------------------------------------
ui_step_start 3
[ "$SETUP_IN_PLASMA" = 1 ] && ui_status "Reloading Plasma..."
finish_session
[[ " $COMPONENTS " == *" taskbar "* ]] && offer_taskbar
apply_taskbar
[[ " $COMPONENTS " == *" startmenu "* ]] && restart_start_menu
save_settings
ui_step_done 3

lines=("Setup has finished installing Chicago95 for Plasma." "")
[ "$SETUP_DRY_RUN" = 1 ] && lines=("Dry run: nothing was changed. The log lists every action:" "   $SETUP_LOG" "")
[ "$SETUP_DRY_RUN" = 1 ] || lines+=("Every file Setup copied is listed in the log: $SETUP_LOG"
  "Your original files are saved in ~/.local/share/chicago95/backup-*"
  "To remove everything and put them back: ./uninstall.sh")
[[ " $COMPONENTS " == *" startmenu "* ]] && lines+=("Start button logo: $(start_logo_file) (replace it and log out to change it)")
ui_message "Setup Complete" "${lines[@]}"
offer_logout
ui_restore
