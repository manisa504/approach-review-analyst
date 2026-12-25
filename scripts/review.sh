#!/usr/bin/env bash
# Start the local review page. Stop it with Control and C.
cd "$(dirname "$0")/.." || exit 1
export DYLD_LIBRARY_PATH="$PWD/.venv/lib/python3.12/site-packages/sklearn/.dylibs"
exec .venv/bin/python -m approach_review.desk
