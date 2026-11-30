#!/bin/bash
export PATH=/usr/local/bin:/usr/bin:/bin:/sbin
BASE="$HOME/sdr"
LOG="$BASE/watchdog.log"
STAMP="$BASE/.last_auto_reboot"
MAX_CYCLE=${MAX_CYCLE:-1500}     # seconds a sweep cycle may run
MAX_ORPHAN=${MAX_ORPHAN:-600}    # seconds an rtl_power may run with no sweep.sh
DRY=${DRY:-0}                    # DRY=1: log only, never kill or reboot
say() { echo "$(date -Is) $*" >> "$LOG"; }

sw=$(ps -eo etimes=,comm= | awk '$2=="sweep.sh" {print $1}' | sort -rn | head -1)
rt=$(ps -eo etimes=,comm= | awk '$2=="rtl_power" {print $1}' | sort -rn | head -1)

act=""
if [ -n "$sw" ] && [ "$sw" -gt "$MAX_CYCLE" ]; then
  act="cycle running ${sw}s"
elif [ -z "$sw" ] && [ -n "$rt" ] && [ "$rt" -gt "$MAX_ORPHAN" ]; then
  act="orphan rtl_power running ${rt}s"
fi
[ -z "$act" ] && exit 0

if [ "$DRY" = "1" ]; then say "DRY: $act; would kill"; exit 0; fi

say "$act; killing"
pkill -9 -x sweep.sh
pkill -9 -x rtl_power
sleep 5

if pgrep -x rtl_power >/dev/null; then
  say "rtl_power survived kill -9 (stuck in USB?)"
  if [ -f "$STAMP" ] && [ -n "$(find "$STAMP" -mmin -360)" ]; then
    say "reboot suppressed: last auto-reboot under 6 h ago"
    exit 1
  fi
  touch "$STAMP"
  say "rebooting"
  sudo -n systemctl reboot
else
  say "recovered; next cron slot starts a fresh cycle"
fi
