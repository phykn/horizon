#!/bin/sh
# rebuilds build/ from src/
mkdir -p build && cp -r src/* build/ && head -c 15000000 /dev/zero > build/bundle.bin
