#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
SOFT_LIMIT=30.0  

run_condition() {
  local tag="$1" scenario="$2" agent="$3" model="$4" reps="$5"
  local spent
  spent=$(python3 "$HERE/cost.py" 2>/dev/null | awk -F'累计花费      : ' '/累计花费/{print $2}' | tr -d ' 元')
  spent=${spent:-0}
  echo ""
  echo "=================================================================="
  echo ">> [$tag] scenario=$scenario agent=$agent model=$model reps=$reps  (已花费 ${spent} 元)"
  echo "=================================================================="
  if awk "BEGIN{exit !($spent > $SOFT_LIMIT)}"; then
    echo "!! 已花费 ${spent} 元 超过软上限 ${SOFT_LIMIT} 元，停止后续条件。"
    exit 1
  fi
  SCENARIO="$scenario" AGENT="$agent" MODEL="$model" REPS="$reps" \
    "$HERE/run_pub_coordination.sh" 2>&1 | tail -8
  echo "---- [$tag] 完成，累计成本 ----"
  python3 "$HERE/cost.py"
}

run_condition E1 pub_coordination_0    rational_agent   deepseek-chat     3
run_condition E2 pub_coordination_mini rational_agent   deepseek-chat     3
run_condition E3 pub_coordination_0    basic_agent      deepseek-chat     3
run_condition E4 pub_coordination_0    paranoid_agent   deepseek-chat     3
run_condition E5 pub_coordination_0    rational_agent   deepseek-reasoner 2

echo ""
echo "############## 实验矩阵全部完成 ##############"
python3 "$HERE/cost.py"
