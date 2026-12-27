#!/usr/bin/env bash
# Held-out regression: the adopted harnesses on tasks the loop never saw, against the old base.
PY="/e/agent/dsh-harness2-upstream/.venv/Scripts/python.exe"
BENCH="E:/agent/harness2-bench/bench.py"
TASKS="E:/agent/harness2-bench/tasks"
STAGE="C:/Users/<user>/AppData/Local/Temp/h2verify-20261226"
LOGS="/c/Users/<user>/AppData/Local/Temp/h2verify-20261226/logs"
run() {  # run <arm> <task-id>
  "$PY" -X utf8 "$BENCH" evaluate "$TASKS/$2" --harness-dir "$STAGE/harness/$1" --label "$1-$2" \
    --repeats 1 --timeout 300 --out-root "$STAGE/eval/heldout" > "$LOGS/heldout-$1-$2.out" 2>&1
  echo "$1-$2 rc=$?" >> "$LOGS/heldout.log"
}
for t in ifeval-181 ifeval-1609 ifeval-2250 ifeval-2590 ifeval-2880 ifeval-3073 ifeval-3434 ifeval-3624; do
  run old-base "$t"; run a1-agg1 "$t"
done
for t in ifeval-16 ifeval-1019 ifeval-1040; do
  run old-base "$t"; run a1-agg1 "$t"
done
for t in ifeval-181 ifeval-1609 ifeval-2250 ifeval-2590 ifeval-2880 ifeval-3073 ifeval-3434 ifeval-3624; do
  run a2-agg1 "$t"
done
echo DONE >> "$LOGS/heldout.log"
