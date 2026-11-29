#!/bin/bash
# run.sh [runner options]: run the game (or ROM=path) in the headless harness.
# The core is BlastEm's unless CORE says otherwise; its pad layout needs -b 0,8,11.
root=$(cd "$(dirname "$0")/../.." && pwd)
core=${CORE:-$root/build/cores/blastem/blastem_libretro.so}     # get_blastem.sh
rom=${ROM:-$root/Gunstar Heroes (USA).md}
pads=()
case "$core" in *blastem*) pads=(-b 0,8,11);; esac
exec "$root/build/runner" "$core" "$rom" "${pads[@]}" "$@"
