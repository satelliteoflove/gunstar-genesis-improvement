# Test harness for the game. The ROM sits in this folder (see README.md).
B := build

all: $(B)/runner

$(B):
	mkdir -p $@

$(B)/runner: tools/harness/runner.c tools/harness/libretro.h | $(B)
	cc -O2 -Wall -Itools/harness -o $@ $< -ldl -lz

check:
	tools/romcheck.py

.PHONY: all check
