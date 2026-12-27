# In a new Mac, as root, at its first start: creates its user, who signs in by themselves, and lets SSH in with keys only.
# Arguments: the password, the public keys, the time zone, the region, the port of its screen on the machine that runs it.
set -euo pipefail
password=$1 keys=$2 zone=$3 region=$4 screen=$5
sysadminctl -addUser hermes -fullName Hermes -password "$password" -admin
home=/Users/hermes
createhomedir -c -u hermes >/dev/null
[ -d "$home/Library" ]
dseditgroup -o checkmember -m hermes admin >/dev/null
[ "$(id -u hermes)" -eq 501 ]
systemsetup -settimezone "$zone" >/dev/null 2>&1

# Signs in at each start. macOS wants the password like this, which only root can read.
encoded=$(printf '%s' "$password" | xxd -p | tr -d '\n')
key=(7D 89 52 23 D2 BC DD EA A3 B9 1F)
bytes=($(echo "${encoded}00" | sed 's/../& /g'))
while ((${#bytes[@]} % 12)); do bytes+=(00); done
for i in "${!bytes[@]}"; do printf '%02x' $((0x${bytes[i]} ^ 0x${key[i % 11]})); done | xxd -r -p > /etc/kcpassword
chmod 600 /etc/kcpassword
defaults write /Library/Preferences/com.apple.loginwindow autoLoginUser hermes

# Hermes may not reach your network, so its Mac may not either: only the internet, and its own screen on the machine
# that runs it (10.0.2.2). Hermes does not know the password, so it cannot change this. owi-quiet loads it.
cat > /etc/owi-firewall.conf <<RULES
pass quick on lo0 all
pass in quick proto tcp from any to any port 22 flags any keep state
pass in quick proto udp from any port 67 to any port 68
pass out quick proto udp to any port 67
pass out quick proto { tcp, udp } to 10.0.2.3 port 53
pass out quick proto tcp to 10.0.2.2 port $screen
block return out quick to { 10.0.0.0/8, 172.16.0.0/12, 192.168.0.0/16, 100.64.0.0/10, 169.254.0.0/16 }
pass out quick all flags any keep state
block drop in quick all
RULES
chmod 644 /etc/owi-firewall.conf

mkdir -p "$home/.ssh" "$home/Library/LaunchAgents"
echo "$keys" > "$home/.ssh/authorized_keys"
printf 'PasswordAuthentication no\nKbdInteractiveAuthentication no\nPermitRootLogin no\n' > /etc/ssh/sshd_config.d/010-keys-only.conf
launchctl enable system/com.openssh.sshd

# cua-driver runs in the session of the user, as its documentation says.
cat > "$home/Library/LaunchAgents/com.trycua.cua_driver_daemon.plist" <<'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>com.trycua.cua_driver_daemon</string>
  <key>ProgramArguments</key><array>
    <string>/Applications/CuaDriver.app/Contents/MacOS/cua-driver</string><string>serve</string><string>--no-overlay</string>
  </array>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><true/>
  <key>LimitLoadToSessionType</key><string>Aqua</string>
</dict></plist>
PLIST
chown -R hermes:staff "$home/.ssh" "$home/Library/LaunchAgents"
chmod 700 "$home/.ssh"
chmod 600 "$home/.ssh/authorized_keys"

# No questions at the first sign-in, no animations, nothing that opens by itself.
settings() { launchctl asuser 501 sudo -H -u hermes defaults "$@" || echo "Not set: $*"; }  # 501 is the first user

product=$(sw_vers -productVersion) build=$(sw_vers -buildVersion)
for key in DidSeeCloudSetup DidSeeSiriSetup DidSeePrivacy DidSeeAppearanceSetup DidSeeScreenTime DidSeeTouchIDSetup \
           DidSeeAccessibility DidSeeTrueTonePrivacy DidSeeActivationLock DidSeeApplePaySetup DidSeeAvatarSetup \
           DidSeeSyncSetup DidSeeSyncSetup2 DidSeeiCloudLoginForStorageServices DidSeeLockdownMode DidSeeTermsOfAddress \
           DidSeeIntelligence SkipFirstLoginOptimization; do
  settings write com.apple.SetupAssistant "$key" -bool true
done
settings write com.apple.SetupAssistant LastSeenCloudProductVersion "$product"
settings write com.apple.SetupAssistant LastSeenBuddyBuildVersion "$build"
settings write com.apple.SetupAssistant LastSeenSiriProductVersion "$product"
settings write NSGlobalDomain AppleLocale "en_$region"
# Only this language, or macOS downloads 5 GB of dictionaries and fonts for all of its own.
settings write NSGlobalDomain AppleLanguages -array en-US
defaults write /Library/Preferences/.GlobalPreferences AppleLanguages -array en-US
settings write com.apple.universalaccess reduceMotion -bool true
settings write com.apple.universalaccess reduceTransparency -bool true
settings write NSGlobalDomain NSAutomaticWindowAnimationsEnabled -bool false
# What Hermes types stays as it is.
for key in SpellingCorrection Capitalization PeriodSubstitution DashSubstitution QuoteSubstitution TextCompletion \
           InlinePrediction; do
  settings write NSGlobalDomain "NSAutomatic${key}Enabled" -bool false
done
settings write NSGlobalDomain NSWindowResizeTime -float 0.001
settings write com.apple.dock launchanim -bool false
settings write com.apple.dock autohide -bool true
settings write com.apple.dock expose-animation-duration -float 0
settings write com.apple.finder DisableAllAnimations -bool true
settings write com.apple.finder CreateDesktop -bool false
settings write com.apple.loginwindow TALLogoutSavesState -bool false
settings write com.apple.NetworkBrowser DisableAirDrop -bool true
settings write com.apple.assistant.support "Assistant Enabled" -bool false
settings write com.apple.AdLib allowApplePersonalizedAdvertising -bool false
settings -currentHost write com.apple.screensaver idleTime -int 0
settings -currentHost write com.apple.coreservices.useractivityd ActivityAdvertisingAllowed -bool false
settings -currentHost write com.apple.coreservices.useractivityd ActivityReceivingAllowed -bool false

# cua-driver may take pictures of the screen without a question, and without one every month after.
approvals="$home/Library/Group Containers/group.com.apple.replayd"
mkdir -p "$approvals"
cat > "$approvals/ScreenCaptureApprovals.plist" <<'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict><key>com.trycua.driver</key><dict>
  <key>kScreenCaptureAlertableUsageCount</key><integer>1</integer>
  <key>kScreenCaptureApprovalLastAlerted</key><date>2100-01-01T00:00:00Z</date>
  <key>kScreenCaptureApprovalLastUsed</key><date>2100-01-01T00:00:00Z</date>
  <key>kScreenCapturePrivacyHintDate</key><date>2100-01-01T00:00:00Z</date>
  <key>kScreenCapturePrivacyHintPolicy</key><integer>2592000</integer>
</dict></dict></plist>
PLIST
chown -R hermes:staff "$home/Library/Group Containers"
chmod 700 "$home/Library/Group Containers" "$approvals"
chmod 600 "$approvals/ScreenCaptureApprovals.plist"

# macOS is set up: nobody has to answer its questions. `owi mac build` said that you accept its license, and this is
# where macOS remembers it.
touch /var/db/.AppleSetupDone /var/db/.AppleDiagnosticsSetupDone
rm -f /var/db/.AppleSetupTermsOfService
sync
