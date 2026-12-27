# In a Mac, as root: installs cua-driver, which sees and uses the apps, unless it has this version.
# Arguments: the version, and its checksum.
set -euo pipefail
version=$1 checksum=$2 app=/Applications/CuaDriver.app
signer() { codesign -d -r- "$1" 2>/dev/null | sed -n 's/^designated => //p'; }
[ "$(defaults read "$app/Contents/Info" CFBundleShortVersionString 2>/dev/null)" != "$version" ] || exit 0
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
package=cua-driver-rs-$version-darwin-universal
curl -fsSLO "https://github.com/trycua/cua/releases/download/cua-driver-rs-v$version/$package.tar.gz"
echo "$checksum  $package.tar.gz" | shasum -a 256 -c -
tar -xzf "$package.tar.gz"
if [ -d "$app" ]; then
  # base.sh allowed the signer of the app to use the screen. With another one, the driver would not work any more.
  codesign --verify --deep --strict "$package/CuaDriver.app"
  [ "$(signer "$package/CuaDriver.app")" = "$(signer "$app")" ] || { echo "Another signer: this needs a new base."; exit 1; }
  mv "$app" old.app
fi
cp -R "$package/CuaDriver.app" "$app"
# In a Mac that is in use, the driver runs already.
launchctl kickstart -k gui/501/com.trycua.cua_driver_daemon 2>/dev/null || true
