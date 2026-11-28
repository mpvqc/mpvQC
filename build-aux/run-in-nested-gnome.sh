#!/usr/bin/env bash
# SPDX-FileCopyrightText: mpvQC developers
#
# SPDX-License-Identifier: MIT
#
# Run the app inside a nested GNOME Shell, to check the Linux window code against mutter from a session that isn't
# GNOME. The shell runs in a toolbox container that the first run creates; the app runs on the host.
# Arguments are passed on to the app.

set -euo pipefail

if [[ "$(uname -s)" != "Linux" ]]; then
    echo "error: nested GNOME Shell is Linux-only" >&2
    exit 1
fi

for tool in toolbox podman uv gdbus; do
    command -v "$tool" >/dev/null || {
        echo "error: $tool not found" >&2
        exit 1
    }
done

name="mpvqc-nested-gnome"
display="wayland-$name"
repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
runtime_dir="${XDG_RUNTIME_DIR:?}"
state_dir="$runtime_dir/$name"
shell_command="gnome-shell --devkit --wayland-display $display"

if pgrep -f -- "$shell_command" >/dev/null; then
    echo "error: a nested GNOME Shell is already running, close its window first" >&2
    exit 1
fi

# nautilus is the file chooser the GNOME portal hands out
packages=(dbus-daemon gnome-control-center gnome-shell mutter-devkit nautilus xdg-desktop-portal-gnome)

podman container exists "$name" || toolbox create --assumeyes "$name"
toolbox run --container "$name" rpm --query "${packages[@]}" >/dev/null ||
    toolbox run --container "$name" sudo dnf install --assumeyes "${packages[@]}"

rm -f "$runtime_dir/$display" "$runtime_dir/$display.lock"
rm -rf "$state_dir"
mkdir -p "$state_dir"

# The nested shell keeps its settings in a dconf database of its own, so nothing set there reaches the host's.
# dconf turns the database name into a D-Bus object path, which allows no hyphen.
echo "user-db:mpvqcnestedgnome" >"$state_dir/dconf-profile"

portal=""
for candidate in /usr/libexec/xdg-desktop-portal /usr/lib/xdg-desktop-portal; do
    [[ -x "$candidate" ]] && portal="$candidate" && break
done
if [[ -z "$portal" ]]; then
    echo "error: xdg-desktop-portal not found on the host" >&2
    exit 1
fi
portal_pid=""

cleanup() {
    [[ -n "$portal_pid" ]] && kill "$portal_pid" 2>/dev/null
    pkill -f -- "$shell_command" || true
    rm -rf "$state_dir"
}
trap cleanup EXIT

# Settings, the shell's schema overrides (edge tiling among them) and the portal backends only apply when the
# desktop is named GNOME; the host session's name would otherwise leak in.
toolbox run --container "$name" env \
    XDG_CURRENT_DESKTOP=GNOME \
    XDG_SESSION_DESKTOP=gnome \
    DCONF_PROFILE="$state_dir/dconf-profile" \
    dbus-run-session -- sh -c '
        printf "%s" "$DBUS_SESSION_BUS_ADDRESS" > "$1"
        gsettings set org.gnome.desktop.background picture-options none
        gsettings set org.gnome.desktop.background color-shading-type solid
        gsettings set org.gnome.desktop.background primary-color "#d3d3d3"
        exec gnome-shell --devkit --wayland-display "$2"
    ' sh "$state_dir/bus-address" "$display" >"$state_dir/shell.log" 2>&1 &

# Up to 30 seconds for CONDITION, a command line, to succeed
wait_for() {
    for _ in $(seq 150); do
        "$@" 2>/dev/null && return 0
        sleep 0.2
    done
    return 1
}

# The devkit viewer adds the monitor after the socket exists; an app that connects earlier starts without a screen.
if ! wait_for grep -q "Added virtual monitor" "$state_dir/shell.log"; then
    echo "error: the nested GNOME Shell did not start:" >&2
    tail -n 20 "$state_dir/shell.log" >&2
    exit 1
fi

echo "Nested GNOME Shell is up. Make its window fullscreen for a sharp picture on a fractionally scaled display."

export XDG_CURRENT_DESKTOP=GNOME
DBUS_SESSION_BUS_ADDRESS="$(<"$state_dir/bus-address")"
export DBUS_SESSION_BUS_ADDRESS

# The app joins the nested session's bus, so the portal answers with the nested shell's settings. The container's
# portal refuses a caller from the host, because it can't open that process under /proc from its user namespace.
# The host's portal takes its place on the nested bus and still hands the work to the backend in the container.
DCONF_PROFILE="$state_dir/dconf-profile" "$portal" --replace >"$state_dir/portal.log" 2>&1 &
portal_pid=$!
if ! wait_for gdbus call --session --dest org.freedesktop.portal.Desktop \
    --object-path /org/freedesktop/portal/desktop \
    --method org.freedesktop.portal.Settings.ReadOne org.freedesktop.appearance color-scheme >/dev/null; then
    echo "error: the portal did not come up on the nested session's bus:" >&2
    tail -n 20 "$state_dir/portal.log" >&2
    exit 1
fi

env_file=()
[[ -f "$repo_root/.env" ]] && env_file=(--env-file "$repo_root/.env")

cd "$repo_root"
status=0
WAYLAND_DISPLAY="$display" uv run "${env_file[@]}" main.py "$@" || status=$?

# Closing the nested shell's window takes the app down with it, which is a normal way to end
pgrep -f -- "$shell_command" >/dev/null || status=0
exit "$status"
