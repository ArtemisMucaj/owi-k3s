#!/bin/bash
# In place of bots/desktop/launcher.sh of Hermes (written for 1.1.1): starts its Linux desktop as usual, and gets the
# screen of the Mac too. The view of Hermes shows what rfb.sock points to: the Mac if it is on. /mac/screen changes it.
set -euo pipefail
folder=$(dirname "$HERMES_BD_SOCKET")
view=$HERMES_BD_SOCKET
rm -f "$view" "$folder/rfb-mac.sock" "$folder/rfb-linux.sock"
# The port of that screen, and 10.0.2.2, which is this machine seen from the Mac: only the two of them can open it.
screen=10.0.2.2:$(</mac-connection/screen-port)
(
  umask 077
  while kill -0 $$ 2>/dev/null; do
    rm -f "$folder/rfb-mac.sock"
    ssh -N -F /mac/ssh_config -o ExitOnForwardFailure=yes -L "$folder/rfb-mac.sock:$screen" mac &
    tunnel=$!
    while kill -0 $$ 2>/dev/null && kill -0 "$tunnel" 2>/dev/null; do sleep 2; done
    kill "$tunnel" 2>/dev/null || true
    sleep 5
  done
) &
(
  for _ in $(seq 80); do [[ -S $folder/rfb-mac.sock ]] && break; sleep 0.1; done
  show=linux
  [[ -S $folder/rfb-mac.sock ]] && show=mac
  ln -sfn "rfb-$show.sock" "$view"
) &
export HERMES_BD_SOCKET="$folder/rfb-linux.sock" HERMES_BD_WALLPAPER=/opt/hermes/bots/desktop/wallpaper.png
exec bash /linux-desktop/launcher.sh
