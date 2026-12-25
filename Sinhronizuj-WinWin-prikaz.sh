#!/usr/bin/env bash
DIR=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
bash "$DIR/Sinhronizuj-WinWin.sh"
status=$?
echo
read -r -p 'Pritisni Enter za zatvaranje...'
exit "$status"
