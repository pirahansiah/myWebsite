#!/bin/bash
# Run commands inside the ESP-IDF 4.4 environment (clean shell, no other venv).
set -e
export HOME="${HOME:-/Users/farshid}"
export IDF_PATH="$HOME/oak-depth/esp-idf"
. "$IDF_PATH/export.sh" > "$HOME/oak-depth/idf_export.log" 2>&1
exec bash -c "$1"
