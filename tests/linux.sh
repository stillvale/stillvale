#!/bin/bash
# Runs the native test in a virtual session for each desktop named, for example:
# tests/linux.sh GNOME KDE
set -e
cd "$(dirname "$0")/.."

if [ -z "$STILLVALE_SESSION" ]; then
  for desktop in "$@"; do
    echo "== $desktop"
    home=$(mktemp -d)
    mkdir -m 700 "$home/run"
    HOME=$home XDG_RUNTIME_DIR=$home/run XDG_CURRENT_DESKTOP=$desktop STILLVALE_SESSION=1 \
      xvfb-run -a -s "-screen 0 1920x1080x24" dbus-run-session -- "$0"
  done
  exit
fi

export GDK_BACKEND=x11 LIBGL_ALWAYS_SOFTWARE=1
openbox &
case $XDG_CURRENT_DESKTOP in
  KDE)
    QT_QUICK_BACKEND=software plasmashell &
    timeout 60 bash -c 'until plasma-apply-wallpaperimage "$PWD/ui/art/grove.png"; do sleep 1; done'
    ;;
  XFCE)
    xfconf-query -c xfce4-desktop -n -t string -s "" \
      -p /backdrop/screen0/monitorscreen/workspace0/last-image
    ;;
esac
timeout 150 node tests/native.cjs /usr/bin/stillvale
