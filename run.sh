#!/bin/sh

project_directory="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)" || exit 1
export PATH="$project_directory/.venv/bin:$PATH"
export PYTHONPATH="$project_directory${PYTHONPATH:+:$PYTHONPATH}"
export PYTHONSAFEPATH=1
exec python -m src.main "$@"
