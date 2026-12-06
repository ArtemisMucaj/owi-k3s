#!/bin/sh
# Strata's engine with the settings its server does not pass:
#   --ram-budget-mib  pinned RAM for the experts that do not fit the card; the rest is read from the SSD
#   --chunk 2048      prompt chunk: each chunk reads the experts once, so bigger chunks read prompts faster
#   STRATA_Q4_PLE_IO  the PLE table memory-mapped (the OS caches what it can) instead of locked in RAM
export STRATA_Q4_PLE_IO=mmap
for engine in /opt/strata/components/shapes/q4_lite/engine/*/strata-q4-lite; do :; done
exec "$engine" "$@" --ram-budget-mib "${STRATA_RAM_BUDGET_MIB:-6144}" --chunk 2048
