# In the installer of macOS, as root: erases the empty virtual disk and installs macOS on it.
set -eu
disk=$(diskutil list | awk '/^\/dev\/.*physical/ {name=$1} $1=="0:" && $2 ~ /^\*?[0-9.]+$/ {if (!blank++) print name}')
[ -n "$disk" ] && [ "$(echo "$disk" | wc -l)" -eq 1 ] || { echo "Expected one empty disk, found: $disk"; exit 1; }
diskutil eraseDisk APFS Mac "$disk"
app="/$(cd / && ls -d Install\ macOS*.app)"
(trap '' HUP; exec "$app/Contents/Resources/startosinstall" --agreetolicense --nointeraction --volume /Volumes/Mac) \
  > /private/tmp/install.log 2>&1 < /dev/null &
sleep 30
kill -0 $! || { cat /private/tmp/install.log; exit 1; }
