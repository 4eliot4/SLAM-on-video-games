#!/usr/bin/env bash
# start.sh: starts the final run, or continues it. Words after it go to code/run.py, which explains them at its top.
cd "$(dirname "$0")"
[ -x fast/env/bin/python ] || { echo "First run setup.sh again: this machine's own disk was emptied."; exit 1; }
case " $* " in *" --"*) exec fast/env/bin/python code/run.py "$@" ;; esac
nohup "$PWD/fast/env/bin/python" "$PWD/code/run.py" "$@" >> console.log 2>&1 < /dev/null &
sleep 5
tail -n 3 console.log
