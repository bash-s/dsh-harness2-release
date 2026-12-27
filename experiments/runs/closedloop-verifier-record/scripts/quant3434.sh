#!/usr/bin/env bash
# Is the a1 harness's failure on ifeval-3434 systematic? Interleave the three arms.
PY="/e/agent/dsh-harness2-upstream/.venv/Scripts/python.exe"
BENCH="E:/agent/harness2-bench/bench.py"
STAGE="C:/Users/<user>/AppData/Local/Temp/h2verify-20261226"
LOGS="/c/Users/<user>/AppData/Local/Temp/h2verify-20261226/logs"
run() {  # run <arm> <task-id> <n>
  "$PY" -X utf8 "$BENCH" evaluate "E:/agent/harness2-bench/tasks/$2" --harness-dir "$STAGE/harness/$1" --label "$1-$2-q$3" \
    --repeats 1 --timeout 300 --out-root "$STAGE/eval/3434" > "$LOGS/q3434-$1-$3.out" 2>&1
  echo "$1-$3 rc=$?" >> "$LOGS/q3434.log"
}
for i in 1 2 3 4 5; do run old-base ifeval-3434 $i; run a1-agg1 ifeval-3434 $i; done
run a2-agg1 ifeval-3434 1; run a2-agg1 ifeval-3434 2
echo DONE >> "$LOGS/q3434.log"
