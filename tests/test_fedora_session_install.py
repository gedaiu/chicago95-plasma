from conftest import run_bash_with_steps_result


def test_fedora_login_installs_sddm_and_selects_it_after_copying_the_theme(tmp_path):
    result = run_bash_with_steps_result(
        tmp_path,
        """
        set -e
        SETUP_DISTRO=fedora SETUP_LOGIN_STYLE=classic SETUP_LOGIN_ICON=keys
        SETUP_LOGIN_TITLE= SETUP_LOGIN_MESSAGE= SETUP_SCALE=1
        readlink() { echo /usr/lib/systemd/system/gdm.service; }
        command() { if [[ "$*" == "-v sddm" ]]; then return 1; fi; builtin command "$@"; }
        ui_sudo() { :; }
        show_copy() { :; }
        sudo() { echo "$*" >> "$HOME/commands"; if [[ "$1" == tee ]]; then cat >/dev/null; fi; }
        step_sddm
        """,
    )
    assert result.returncode == 0, result.stderr
    commands = (tmp_path / "commands").read_text().splitlines()
    assert commands.index("dnf install -y sddm sddm-wayland-plasma") < commands.index(
        "tee /etc/sddm.conf.d/zz-chicago95.conf"
    )
    assert commands[-1] == "systemctl enable --force sddm.service"
    assert "display-manager:gdm.service" in (tmp_path / ".local/share/chicago95/installed-files.txt").read_text()


def test_fedora_boot_rebuilds_the_default_kernel_and_adds_rhgb_to_quiet_boot(tmp_path):
    (tmp_path / "src/Chicago95/Plymouth/Chicago95").mkdir(parents=True)
    result = run_bash_with_steps_result(
        tmp_path,
        """
        set -e
        SETUP_DISTRO=fedora SETUP_BOOT_STYLE=classic SETUP_LOG="$HOME/log"
        rpm() { return 0; }
        plymouth-set-default-theme() { echo bgrt; }
        show_copy() { :; }
        ui_status() { :; }
        ui_sudo() { :; }
        sudo() {
          echo "$*" >> "$HOME/commands"
          case "$*" in
            'grubby --default-kernel') echo /boot/vmlinuz-test ;;
            'grubby --info=/boot/vmlinuz-test') echo 'args="ro quiet"' ;;
            'tee '*) cat >/dev/null ;;
          esac
        }
        step_plymouth
        """,
    )
    assert result.returncode == 0, result.stderr
    commands = (tmp_path / "commands").read_text().splitlines()
    assert "dracut --force --kver test" in commands
    assert "grubby --update-kernel=/boot/vmlinuz-test --args=rhgb" in commands
    assert "rhgb:/boot/vmlinuz-test" in (tmp_path / ".local/share/chicago95/installed-files.txt").read_text()
