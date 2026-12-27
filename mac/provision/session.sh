# In a new Mac, as its user, in their first session: checks that Hermes will be able to use it.
driver=/Applications/CuaDriver.app/Contents/MacOS/cua-driver
for _ in $(seq 60); do
  permissions=$("$driver" permissions status 2>&1)
  [ "$(echo "$permissions" | grep -c '✅ on')" -eq 2 ] && break
  sleep 3
done
[ "$(echo "$permissions" | grep -c '✅ on')" -eq 2 ] || { echo "cua-driver may not see and use the Mac: $permissions"; exit 1; }
"$driver" telemetry disable >/dev/null
"$driver" call get_desktop_state '{"session":"check"}' | grep -q '"capture_id"' || { echo "cua-driver cannot take pictures of the screen."; exit 1; }
csrutil status | grep -q 'enabled\.$' || { echo "The protections of macOS are off."; exit 1; }
killall NotificationCenter 2>/dev/null  # what it says about new apps
echo "macOS $(sw_vers -productVersion), with its protections on. cua-driver sees and uses it."
