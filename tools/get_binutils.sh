#!/bin/sh
# Fetch GNU binutils for the 68000 into build/m68k-binutils, without installing anything.
# The patch's assembly in patch/ is built with its assembler and linker (tools/asm.py).
# It's Debian's own package, unpacked in place, so it needs apt but not root.
set -e
cd "$(dirname "$0")/.."
mkdir -p build/m68k-binutils
cd build/m68k-binutils
apt-get download binutils-m68k-linux-gnu
dpkg -x binutils-m68k-linux-gnu_*.deb .
usr/bin/m68k-linux-gnu-as --version | head -1
