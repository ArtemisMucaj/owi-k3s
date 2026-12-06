#!/bin/sh
# Starts Strata with a RAM budget for the model's experts. Strata's own start sizes the pinned RAM from
# the whole machine and would run it out of memory next to Open WebUI and Rakazo, and its server leaves
# out the engine flags that set a budget, so the engine is started through strata-engine.sh.
set -eu
CONFIG=/data/install/strata-$MODEL_ID.json
RUN=/tmp/run.json

# First start: Strata's own setup downloads and checks the model, makes the tokenizer and writes
# $CONFIG. When it starts loading the model this script exits, which stops the container (the host's
# AppArmor profile does not let it signal the setup), and Kubernetes starts it again on the path below.
if [ ! -f "$CONFIG" ]; then
  /opt/strata/entrypoint.sh run >/tmp/setup.log 2>&1 &
  tail -f /tmp/setup.log &
  until grep -q "Starting the engine" /tmp/setup.log; do
    grep -q "^\[X\]" /tmp/setup.log && { echo "Strata's setup failed" >&2; exit 1; }
    sleep 1
  done
  echo "Strata is set up; restarting to start it with the RAM budget."
  exit 0
fi

# The installed config, with the engine replaced by the wrapper and the MTP drafter off (it takes VRAM
# the experts use better here).
/opt/strata/terminal/python/bin/python3 -I - "$CONFIG" "$RUN" <<'PY'
import json, sys
c = json.load(open(sys.argv[1]))
c["exe"] = "/opt/owi/strata-engine.sh"
c["qwen4_mtp_mode"] = "off"
json.dump(c, open(sys.argv[2], "w"), indent=1)
PY

cd /opt/strata/terminal
exec /opt/strata/terminal/python/bin/python3 serve/server.py --engine strata --config "$RUN" \
  --host 0.0.0.0 --port 8080 --api-key "$STRATA_API_KEY"
