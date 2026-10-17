#!/bin/sh
# batocera-holidays installer. Run ON the Batocera box.
#   curl -fsSL <raw>/install.sh | sh           # install
#   sh install.sh --update                      # refresh code, keep config/pools
#   sh install.sh --uninstall [--purge]         # remove (–-purge also drops config)
#   sh install.sh --config                       # print config location
set -eu

HOLIDAY_HOME="${HOLIDAY_HOME:-/userdata/system/holiday}"
SERVICE_DIR="${SERVICE_DIR:-/userdata/system/services}"
SERVICE="$SERVICE_DIR/custom_service"
SRC_URL="${SRC_URL:-https://raw.githubusercontent.com/t3chnaztea/batocera-holidays/main}"
REPO_URL="${REPO_URL:-https://github.com/t3chnaztea/batocera-holidays}"
MARK_BEGIN="# >>> batocera-holidays >>>"
MARK_END="# <<< batocera-holidays <<<"

log() { printf '%s\n' "$*"; }

fetch_pkg() {
    # When piped from curl, fetch the tarball; when run from a checkout, copy local.
    if [ -d "./holiday" ]; then
        mkdir -p "$HOLIDAY_HOME"
        cp -r ./holiday ./service "$HOLIDAY_HOME/"
    else
        mkdir -p "$HOLIDAY_HOME"
        tmp=$(mktemp -d)
        trap 'rm -rf "$tmp"' EXIT
        curl -fsSL "$REPO_URL/archive/refs/heads/main.tar.gz" -o "$tmp/src.tgz"
        tar xzf "$tmp/src.tgz" -C "$tmp" --strip-components=1
        cp -r "$tmp/holiday" "$tmp/service" "$HOLIDAY_HOME/"
        rm -rf "$tmp"
    fi
}

seed_config() {
    if [ ! -f "$HOLIDAY_HOME/seasons.toml" ]; then
        if [ -f ./seasons.example.toml ]; then
            cp ./seasons.example.toml "$HOLIDAY_HOME/seasons.toml"
            mkdir -p "$HOLIDAY_HOME/pools"
            for ex in ./pools/*.example.txt; do
                base=$(basename "$ex" .example.txt)
                cp "$ex" "$HOLIDAY_HOME/pools/$base.txt"
            done
        else
            tmp=$(mktemp -d)
            trap 'rm -rf "$tmp"' EXIT
            curl -fsSL "$SRC_URL/seasons.example.toml" -o "$tmp/seasons.toml"
            mkdir -p "$tmp/pools"
            curl -fsSL "$SRC_URL/pools/halloween.example.txt" -o "$tmp/pools/halloween.txt"
            curl -fsSL "$SRC_URL/pools/christmas.example.txt" -o "$tmp/pools/christmas.txt"
            mkdir -p "$HOLIDAY_HOME/pools"
            mv "$tmp/seasons.toml" "$HOLIDAY_HOME/seasons.toml"
            mv "$tmp/pools/"* "$HOLIDAY_HOME/pools/"
        fi
        log "seeded default seasons.toml + pools (edit them, then run discover)"
    else
        log "kept existing seasons.toml"
    fi
}

register_service() {
    mkdir -p "$SERVICE_DIR"
    [ -f "$SERVICE" ] || { printf '#!/bin/sh\n' > "$SERVICE"; chmod +x "$SERVICE"; }
    if ! grep -q "$MARK_BEGIN" "$SERVICE"; then
        {
            printf '%s\n' "$MARK_BEGIN"
            printf "pgrep -f holiday-loop.sh >/dev/null 2>&1 || HOLIDAY_HOME='%s' sh '%s/service/holiday-loop.sh' &\n" "$HOLIDAY_HOME" "$HOLIDAY_HOME"
            printf '%s\n' "$MARK_END"
        } >> "$SERVICE"
        log "registered holiday loop in custom_service"
    else
        log "custom_service already has the holiday loop"
    fi
}

unregister_service() {
    [ -f "$SERVICE" ] || return 0
    sed -i "/$MARK_BEGIN/,/$MARK_END/d" "$SERVICE"
    log "removed holiday loop from custom_service"
}

case "${1:-install}" in
    --config) log "config: $HOLIDAY_HOME/seasons.toml"; exit 0 ;;
    --uninstall)
        unregister_service
        pkill -f "$HOLIDAY_HOME/service/holiday-loop.sh" 2>/dev/null && log "stopped running holiday loop" || true
        rm -rf "$HOLIDAY_HOME/holiday" "$HOLIDAY_HOME/service"
        if [ "${2:-}" = "--purge" ]; then rm -rf "$HOLIDAY_HOME"; log "purged config"; fi
        log "uninstalled"; exit 0 ;;
    --update) fetch_pkg; log "code updated (config/pools untouched)"; exit 0 ;;
    install) fetch_pkg; seed_config; register_service
        log "installed. Next: edit $HOLIDAY_HOME/seasons.toml, run:"
        log "  cd $HOLIDAY_HOME && python3 -m holiday discover halloween"
        log "  then prune the CSV into pools/halloween.txt and: python3 -m holiday status"
        exit 0 ;;
    *) log "unknown arg: $1"; exit 2 ;;
esac
