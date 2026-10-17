#!/bin/sh
# batocera-holidays drift loop. Installed into Batocera's custom_service.
# Every 12h: if the effective state differs from what's applied, reconcile.
# Env: HOLIDAY_HOME (install root), HOLIDAY_PYROOT (python module root; defaults to HOLIDAY_HOME).

HOLIDAY_HOME="${HOLIDAY_HOME:-/userdata/system/holiday}"
# Bridge: the Python CLI reads config/state/override/log from HOLIDAY_DIR. Pin it to the
# install root so a relocated install (HOLIDAY_HOME=/some/other/path) still reads its own config.
export HOLIDAY_DIR="${HOLIDAY_DIR:-$HOLIDAY_HOME}"
PYROOT="${HOLIDAY_PYROOT:-$HOLIDAY_HOME}"

while true; do
    # One status call gives both sides; "applied" is the CLI's own state file under HOLIDAY_DIR.
    STATUS=$(cd "$PYROOT" && python3 -m holiday status --json 2>/dev/null)
    EFFECTIVE=$(printf '%s' "$STATUS" \
        | python3 -c 'import sys,json; print(json.load(sys.stdin)["effective"])' 2>/dev/null)
    CURRENT=$(printf '%s' "$STATUS" \
        | python3 -c 'import sys,json; print(json.load(sys.stdin)["applied"])' 2>/dev/null)
    if [ -n "$EFFECTIVE" ] && [ "$EFFECTIVE" != "$CURRENT" ]; then
        (cd "$PYROOT" && python3 -m holiday apply >> "$HOLIDAY_HOME/holiday.log" 2>&1)
    fi
    sleep 43200   # 12h; transitions are date-boundary events
done
