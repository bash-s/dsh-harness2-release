#!/usr/bin/env bash
PY="/e/agent/dsh-harness2-upstream/.venv/Scripts/python.exe"
BENCH="E:/agent/harness2-bench/bench.py"
STAGE="C:/Users/<user>/AppData/Local/Temp/h2verify-20261226"
LOGS="/c/Users/<user>/AppData/Local/Temp/h2verify-20261226/logs"
run() {  # run <arm> <task-id> <n>
  "$PY" -X utf8 "$BENCH" evaluate "E:/agent/harness2-bench/tasks/$2" --harness-dir "$STAGE/harness/$1" --label "$1-$2-e$3" \
    --repeats 1 --timeout 300 --out-root "$STAGE/eval/a3" > "$LOGS/e3-$2-$3.out" 2>&1
  echo "$1-$2-e$3 rc=$?" >> "$LOGS/evala3.log"
}
for i in 1 2 3 4 5; do run a3-agg1 ifeval-3434 $i; done
for i in 1 2 3 4; do run a3-agg1 ifeval-1954 $i; done
run a3-agg1 ifeval-181 1; run a3-agg1 ifeval-2250 1; run a3-agg1 ifeval-16 1
echo DONE >> "$LOGS/evala3.log"
