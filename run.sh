#!/bin/sh

CDPATH= cd -- "$(dirname -- "$0")" || exit 1
export PATH="$PWD/.venv/bin:$PATH"
exec python -m src.main "$@"
