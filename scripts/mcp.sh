#!/usr/bin/env bash
# Start the MCP server on this computer. scikit-learn's OpenMP copy lets LightGBM load on a Mac.
cd "$(dirname "$0")/.." || exit 1
export DYLD_LIBRARY_PATH="$PWD/.venv/lib/python3.12/site-packages/sklearn/.dylibs"
exec .venv/bin/python -m "${1:-approach_review.server}"
