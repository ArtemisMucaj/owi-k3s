# In a new macOS that nobody has set up, as root, while its protections are off: what every Mac shares.
# Arguments: the version of cua-driver, and its checksum.
set -euo pipefail
version=$1 checksum=$2
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"

# cua-driver, which sees and uses the apps.
package=cua-driver-rs-$version-darwin-universal
curl -fsSLO "https://github.com/trycua/cua/releases/download/cua-driver-rs-v$version/$package.tar.gz"
echo "$checksum  $package.tar.gz" | shasum -a 256 -c -
tar -xzf "$package.tar.gz"
rm -rf /Applications/CuaDriver.app
cp -R "$package/CuaDriver.app" /Applications/

# Chrome, for the web. Its maker is checked, because Google only offers the latest version.
curl -fsSLO https://dl.google.com/dl/chrome/mac/universal/stable/gcem/GoogleChrome.pkg
pkgutil --check-signature GoogleChrome.pkg | grep -q 'Google LLC (EQHXZ8M8AV)'
installer -pkg GoogleChrome.pkg -target /

# cua-driver may see the screen, and use the mouse and the keyboard. macOS only lets a person allow this, or this file.
requirement=$(codesign -d -r- /Applications/CuaDriver.app 2>/dev/null | sed -n 's/^designated => //p')
[ -n "$requirement" ]
echo "$requirement" | csreq -r- -b requirement.bin
hex=$(xxd -p requirement.bin | tr -d '\n')
for service in kTCCServiceAccessibility kTCCServiceScreenCapture; do
  sqlite3 "/Library/Application Support/com.apple.TCC/TCC.db" "INSERT OR REPLACE INTO access
    (service, client, client_type, auth_value, auth_reason, auth_version, csreq, indirect_object_identifier, flags)
    VALUES ('$service', 'com.trycua.driver', 0, 2, 4, 1, X'$hex', 'UNUSED', 0)"
done

# PerfPowerServices uses a whole core for nothing in a virtual machine. macOS does not let anyone turn it off, so this
# pauses it, each time it starts. It also loads the firewall that user.sh writes.
mkdir -p /usr/local/bin
cat > /usr/local/bin/owi-quiet <<'SCRIPT'
#!/bin/bash
[[ ! -f /etc/owi-firewall.conf ]] || pfctl -E -f /etc/owi-firewall.conf
while :; do
  for pid in $(pgrep -x PerfPowerServices); do
    [[ $(ps -o stat= -p "$pid") == T* ]] || kill -STOP "$pid"
  done
  sleep 10
done
SCRIPT
chmod 755 /usr/local/bin/owi-quiet
cat > /Library/LaunchDaemons/local.owi.quiet.plist <<'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>local.owi.quiet</string>
  <key>ProgramArguments</key><array><string>/usr/local/bin/owi-quiet</string></array>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><true/>
</dict></plist>
PLIST
chmod 644 /Library/LaunchDaemons/local.owi.quiet.plist

# The keyboard of QEMU has the American layout: macOS would ask.
defaults write /Library/Preferences/com.apple.keyboardtype keyboardtype -dict-add 1-1575-0 -int 40

# Nothing in the background: no search index, updates, backups or sleep.
mdutil -a -i off
softwareupdate --schedule off
for key in AutomaticCheckEnabled AutomaticDownload AutomaticallyInstallMacOSUpdates CriticalUpdateInstall ConfigDataInstall; do
  defaults write /Library/Preferences/com.apple.SoftwareUpdate "$key" -bool false
done
defaults write /Library/Preferences/com.apple.commerce AutoUpdate -bool false
tmutil disable || true
pmset -a sleep 0 displaysleep 0 disksleep 0 powernap 0
sync
