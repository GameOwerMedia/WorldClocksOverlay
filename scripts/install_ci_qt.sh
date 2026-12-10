#!/bin/sh
# Install the Qt libraries this project needs. Package names differ between
# Ubuntu releases, so a missing name is skipped instead of failing the job.
set -eu
sudo apt-get update
candidates="
libegl1
libegl1t64
libgl1
libglib2.0-0t64
libglib2.0-0
libdbus-1-3
libfontconfig1
libxkbcommon0
libxkbcommon-x11-0
libxcb-cursor0
libnss3
libxcomposite1
libxrandr2
libxi6
libxcb-xinerama0
libxcb-icccm4
libxcb-image0
libxcb-keysyms1
libxcb-render-util0
libxcb-shape0
$*
"
install=""
for pkg in $candidates; do
    if apt-cache show "$pkg" >/dev/null 2>&1; then
        install="$install $pkg"
    fi
done
# shellcheck disable=SC2086
sudo apt-get install -y $install
