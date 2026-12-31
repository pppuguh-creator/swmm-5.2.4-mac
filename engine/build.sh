#!/bin/bash
# Builds the unmodified EPA SWMM 5.2.4 engine as a universal macOS library
set -e; cd "$(dirname "$0")"
clang -O2 -ffp-contract=off -dynamiclib -arch arm64 -arch x86_64 -mmacosx-version-min=11.0 -w -o ../swmmgui/bin/libswmm5.dylib \
  -install_name @rpath/libswmm5.dylib $(ls src/*.c | grep -v "src/main.c") -lm
