# batocera-holidays

Seasonal gamelist rotation for Batocera cabinets. Hides and shows curated ROM pools based on the calendar: Halloween games in October, Christmas games in December, nothing extra the rest of the year. Works by toggling `<hidden>true|false</hidden>` in EmulationStation gamelist.xml files. Only the `<hidden>` tag is ever touched; all other bytes are preserved.

**Why attract mode?** A cabinet running unattended cycles through available games as a screensaver. With `batocera-holidays`, that loop naturally surfaces seasonal content right before the holiday and goes quiet after. No manual intervention needed once the pools are built.

---

## Requirements

- Python 3.11 or later (uses `tomllib`, stdlib only, no pip installs)
- Batocera v43+ (the 12h loop registers into the `custom_service` services mechanism, which landed at v43; earlier versions used `custom.sh`)

---

## Install

Run this on the Batocera box:

```sh
curl -fsSL https://raw.githubusercontent.com/t3chnaztea/batocera-holidays/main/install.sh | sh
```

Or clone and run locally from the repo:

```sh
sh install.sh install
```

The installer:
1. Copies the Python package and service script into `$HOLIDAY_HOME` (default `/userdata/system/holiday`)
2. Seeds `seasons.toml` from `seasons.example.toml` if no config exists yet
3. Registers the 12h drift-check loop in `/userdata/system/services/custom_service`

Other installer modes:

```sh
sh install.sh --update      # refresh code only; keeps seasons.toml and pools
sh install.sh --uninstall   # remove code and deregister service; keeps config
sh install.sh --uninstall --purge   # remove everything including config
sh install.sh --config      # print the config path and exit
```

---

## Configuration: seasons.toml

After install, edit `$HOLIDAY_HOME/seasons.toml`. The example config at `seasons.example.toml` in this repo is a working starting point.

```toml
[[season]]
name     = "halloween"
start    = "09-15"
end      = "10-31"
pool     = "pools/halloween.txt"
keywords = ["halloween","haunted","zombie","castlevania","resident evil","horror"]

[[season]]
name     = "christmas"
start    = "11-01"
end      = "01-01"     # wraps: active through New Year's Day
pool     = "pools/christmas.txt"
keywords = ["christmas","santa","xmas","home alone","grinch"]
```

Rules:

- `name`: lowercase alphanumeric/hyphen/underscore. `off` is reserved.
- `start` / `end`: `MM-DD` format. If `end < start`, the window **wraps the new year** (e.g., `11-01` to `01-01` covers November through January 1).
- `pool`: path to a plain-text file of ROM paths, relative to `seasons.toml`.
- `keywords`: used only by `discover` to find candidate ROMs. They don't affect apply.
- **Overlap rule**: the first matching season in the file wins. Order matters.

---

## CLI Reference

Run all commands from the directory containing the `holiday` package, or set `SEASONS_TOML` and `ROMS_DIR` env vars to point elsewhere.

| Command | What it does |
|---|---|
| `python3 -m holiday status` | Show applied/calendar/override/effective state and next transition |
| `python3 -m holiday status --json` | Same, machine-readable JSON |
| `python3 -m holiday preview <season>` | List the pool entries for a season and flag any missing from gamelists |
| `python3 -m holiday force <season>` | Pin a season regardless of date; writes override file; restarts ES |
| `python3 -m holiday auto` | Clear override and apply today's calendar season |
| `python3 -m holiday apply` | Apply the effective season (override if set, else calendar) |
| `python3 -m holiday discover <season>` | Scan gamelists for keyword matches, write `<season>-candidates.csv` |

All apply-family commands (`force`, `auto`, `apply`) accept `--no-restart` to update gamelists without SIGKILLing EmulationStation.

`force` also accepts `off` as the season name to explicitly hide all pool entries.

---

## Why SIGKILL instead of graceful stop?

EmulationStation writes its in-memory gamelist state back to disk on a clean exit. If you edit `gamelist.xml` and then ES shuts down normally, it overwrites your changes. `batocera-holidays` avoids this by sending `SIGKILL` (kill -9), which terminates ES instantly before it can write. The Batocera ES wrapper process detects the crash and respawns ES, which then reads the freshly updated gamelist. Using `--no-restart` defers this until the next natural ES restart.

---

## The 12h service loop

The installer registers a loop in `custom_service` that wakes every 12 hours and checks whether the effective season (override or calendar) matches what was last applied. If there's a drift, it runs `apply` automatically. This covers date-boundary transitions without any cron or manual step.

Logs go to `$HOLIDAY_HOME/holiday.log`.

---

## Building your pools: discover → prune → pool

Pools are plain-text files, one system-relative ROM path per line:

```
nes/Home Alone (USA).zip
snes/Castlevania IV (USA).zip
```

To build one from scratch:

1. `python3 -m holiday discover halloween`

   Scans all `gamelist.xml` files under your ROMs directory for names matching the `keywords` list in `seasons.toml`. Writes `halloween-candidates.csv` with columns: system, name, hidden, rom_path, keywords_matched.

2. Open `halloween-candidates.csv` and delete rows you don't want.

3. Extract the `rom_path` column into `pools/halloween.txt` (the `pool` path in your config).

4. Run `python3 -m holiday preview halloween` to verify the pool resolves correctly against your gamelists.

Candidate CSV files (`*-candidates.csv`) are gitignored and stay local.

**Note for raw-clone evaluators:** this repo ships `pools/halloween.example.txt` and `pools/christmas.example.txt`, but `seasons.toml` references `pools/halloween.txt` / `pools/christmas.txt`. `install.sh` seeds those real names automatically. If you're evaluating from a bare clone without running install, copy `pools/<season>.example.txt` to `pools/<season>.txt` first, or `preview`/`apply` won't find a pool to read.

---

## Safety guarantees

- Only `<hidden>true|false</hidden>` tags are modified; every other byte in `gamelist.xml` is left alone.
- Writes are **atomic**: the new file is written to a `.tmp` sibling, then renamed into place.
- The first time a file is modified, a timestamped backup is created (e.g., `gamelist.xml.bak-holidays-20261031-120000`). Subsequent runs do not create additional backups for the same file.
- To revert: restore the `.bak-holidays-*` file or run `python3 -m holiday force off` to hide everything, then swap your backup back.

---

## Environment variables

| Variable | Read by | Default | Purpose |
|---|---|---|---|
| `HOLIDAY_HOME` | install.sh, service loop | `/userdata/system/holiday` | Install root: where the package is copied and `seasons.toml`/pools are seeded |
| `HOLIDAY_DIR` | Python CLI | `/userdata/system/holiday` | Where the CLI reads config, `state`, `override`, and `holiday.log` |
| `SEASONS_TOML` | Python CLI | `$HOLIDAY_DIR/seasons.toml` | Override the config file location directly |
| `ROMS_DIR` | Python CLI | `/userdata/roms` | Root of the ROM tree |
| `SERVICE_DIR` | install.sh | `/userdata/system/services` | Where `custom_service` lives (advanced/testing override) |

`HOLIDAY_HOME` (install) and `HOLIDAY_DIR` (CLI) point at the same path by default, so a standard install needs neither. The service loop exports `HOLIDAY_DIR` from `HOLIDAY_HOME` automatically, so the 12h loop always reads the right config even for a relocated install.

**For a relocated install:** pass `HOLIDAY_HOME=/your/path` at install time (e.g. `HOLIDAY_HOME=/userdata/system/holiday-rotation sh install.sh install`). For manual CLI calls in that relocated install, also `export HOLIDAY_DIR=/your/path` so the CLI reads from the same place.

---

## More tiny tools for home labs

Agent skills: [unifi](https://github.com/t3chnaztea/unifi-skills) · [home-assistant](https://github.com/t3chnaztea/home-assistant-skills) · [batocera](https://github.com/t3chnaztea/batocera-skills) · [psn](https://github.com/t3chnaztea/awesome-psn-skills) · [arr-stack](https://github.com/t3chnaztea/arr-stack-skills)  
Retro cabinet: [batocera-toolbox](https://github.com/t3chnaztea/batocera-toolbox)  
Home server: [dell-ipmi-fan-control](https://github.com/t3chnaztea/dell-ipmi-fan-control) · [plex-preroll-roulette](https://github.com/t3chnaztea/plex-preroll-roulette)  
PlayStation: [awesome-psnstats](https://github.com/t3chnaztea/awesome-psnstats)  
Desktop: [fastfetch-macos-gradient-hud](https://github.com/t3chnaztea/fastfetch-macos-gradient-hud)

## License

MIT. See [LICENSE](LICENSE).
