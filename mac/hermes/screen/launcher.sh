#!/bin/bash
# In place of bots/desktop/launcher.sh of Hermes (written for 1.1.3): starts its Linux desktop as usual, and gets the
# screen of the Mac too. The view of Hermes shows what rfb.sock points to: the Mac while it is on, or what /mac-screen/show chose.
set -euo pipefail
folder=$(dirname "$HERMES_BD_SOCKET")
view=$HERMES_BD_SOCKET
rm -f "$view" "$folder/rfb-mac.sock" "$folder/rfb-linux.sock" "$folder/rfb-chosen"
show() { [[ -e $folder/rfb-chosen ]] || ln -sfn "rfb-$1.sock" "$view"; }
screen=$(</mac-connection/screen)  # seen from the Mac
# Tells the bots of every Hermes that someone has control of the Mac in this view: user-has-control looks for this file.
# It must stay fresh, so that a view that crashed does not stop them forever.
control=/mac-lock/user-$HOSTNAME${folder//\//-}
share_control() {
  if [[ $view -ef $folder/rfb-mac.sock && $(cat "$folder/lease.json" 2>/dev/null) == *'"holder": "human"'* ]]; then
    touch "$control"
  elif [[ -e $control ]]; then
    rm -f "$control"
  fi
}
(
  # Hermes gives its screen a lock. This loop may outlive the screen, so it must not hold it.
  if [[ -n ${HERMES_BD_LOCK_FD:-} ]]; then exec {HERMES_BD_LOCK_FD}>&-; fi
  umask 077
  while kill -0 $$ 2>/dev/null; do
    rm -f "$folder/rfb-mac.sock"
    ssh -N -F /mac/ssh_config -o ControlPath=none -o ExitOnForwardFailure=yes -L "$folder/rfb-mac.sock:$screen" mac &
    tunnel=$!
    while [[ ! -S $folder/rfb-mac.sock ]] && kill -0 "$tunnel" 2>/dev/null; do sleep 0.1; done
    if [[ -S $folder/rfb-mac.sock ]]; then show mac; else show linux; fi
    while kill -0 $$ 2>/dev/null && kill -0 "$tunnel" 2>/dev/null; do share_control; sleep 0.5; done
    rm -f "$control"
    kill "$tunnel" 2>/dev/null || true
    show linux
    sleep 5
  done
) &
export HERMES_BD_SOCKET="$folder/rfb-linux.sock" HERMES_BD_WALLPAPER=/opt/hermes/bots/desktop/wallpaper.png
exec bash /linux-desktop/launcher.sh
