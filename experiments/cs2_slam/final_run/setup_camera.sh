#!/usr/bin/env bash
# Install the original pipeline, then select camera-only inference for whole rounds.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
work=${1:?Pass a separate absolute work directory}
[[ "$work" = /* && "$work" != / ]] || exit 2
bash "$here/setup.sh" "$work"
cp "$here"/recovery/code/*.py "$work/code/"
cd "$work"
grep -Fq 'line = " ".join(LW + ["run", "frames", "rounds.csv"' code/run.py
sed -i '/line = .*"rounds.csv"/s/LW + /[PY, f"{CODE}\/round_only.py"] + /' code/run.py
fast/env/bin/python code/run.py --list loop_rounds | grep -F 'round_only.py'
