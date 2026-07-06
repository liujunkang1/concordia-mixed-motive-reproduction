#!/usr/bin/env bash
BASE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$BASE" || exit 1
LOG="$BASE/finish_cross.log"
PYBIN="$BASE/concordia/.venv/bin/python"
say() { echo "[$(date '+%m-%d %H:%M:%S')] $*" | tee -a "$LOG"; }

SCN="labor_collective_action__fixed_rule_boss_0 pub_coordination_0 haggling_0 reality_show_circa_2003_prisoners_dilemma_0 state_formation_0"

say "===== 决赛(5 substrate × 1 场景, REPS=1, PAR=16)start ====="

set -a; source "$BASE/.env"; set +a
export OMP_NUM_THREADS=1 TOKENIZERS_PARALLELISM=false MKL_NUM_THREADS=1

say "starting run_cross.py ..."
PAR=16 REPS=1 MODEL=deepseek-chat EMBEDDER=all-MiniLM-L6-v2 \
  RESULTS_DIR="$BASE/results_cross" SCENARIOS="$SCN" \
  "$PYBIN" run_cross.py > "$BASE/results_cross_run.log" 2>&1
say "决赛 finished: $(grep -cE '^\[[0-9]+/100\]' results_cross_run.log 2>/dev/null) jobs, $(grep -cE 'FAIL' results_cross_run.log 2>/dev/null) FAIL."

say "computing 决赛 cross-play Elo -> results_cross_ranking.txt"
MODEL=deepseek-chat EMBEDDER=all-MiniLM-L6-v2 RESULTS_DIR="$BASE/results_cross" \
  "$PYBIN" cross_elo.py > "$BASE/results_cross_ranking.txt" 2>&1
say "--- 决赛(交叉对局)Elo ---"; cat "$BASE/results_cross_ranking.txt" | tee -a "$LOG"

say "===== 决赛 ALL DONE =====  -> results_cross_ranking.txt"
date > "$BASE/PIPELINE_DONE"
