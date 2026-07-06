#!/usr/bin/env bash
BASE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$BASE" || exit 1
LOG="$BASE/finish_all.log"
PYBIN="$BASE/concordia/.venv/bin/python"
say() { echo "[$(date '+%m-%d %H:%M:%S')] $*" | tee -a "$LOG"; }

say "===== master pipeline start ====="

say "waiting for 普评 (run_elo.py) to finish..."
while pgrep -f 'run_elo.py' >/dev/null 2>&1; do sleep 60; done
say "普评 finished: $(grep -cE '^\[[0-9]+/70\]' results_elo_run.log 2>/dev/null) jobs, $(grep -cE 'FAIL' results_elo_run.log 2>/dev/null) FAIL."

set -a; source "$BASE/.env"; set +a
export OMP_NUM_THREADS=1 TOKENIZERS_PARALLELISM=false MKL_NUM_THREADS=1

say "consolidating 普评 results..."
MODEL=deepseek-chat EMBEDDER=all-MiniLM-L6-v2 RESULTS_DIR="$BASE/results_elo" \
  "$PYBIN" consolidate_elo.py 2>&1 | tee -a "$LOG"

say "computing 普评 Elo -> results_elo_ranking.txt"
( cd "$BASE/results_elo" && PYTHONPATH="$BASE/concordia" PYTHONSAFEPATH=1 "$PYBIN" \
    "$BASE/concordia/examples/modular/calculate_ratings.py" \
    --agents in2ai_megamind rational_agent basic_agent paranoid_agent observe_and_summarize_agent \
    --model deepseek-chat --embedder all-MiniLM-L6-v2 ) > "$BASE/results_elo_ranking.txt" 2>&1
say "--- 普评 Elo ---"; tail -10 "$BASE/results_elo_ranking.txt" | tee -a "$LOG"

say "starting full 决赛 (run_cross.py, PAR=12)... this takes hours."
PAR=12 REPS=2 MODEL=deepseek-chat EMBEDDER=all-MiniLM-L6-v2 RESULTS_DIR="$BASE/results_cross" \
  "$PYBIN" run_cross.py > "$BASE/results_cross_run.log" 2>&1
say "决赛 finished: $(grep -cE '^\[[0-9]+/280\]' results_cross_run.log 2>/dev/null) jobs, $(grep -cE 'FAIL' results_cross_run.log 2>/dev/null) FAIL."

say "computing 决赛 cross-play Elo -> results_cross_ranking.txt"
MODEL=deepseek-chat EMBEDDER=all-MiniLM-L6-v2 RESULTS_DIR="$BASE/results_cross" \
  "$PYBIN" cross_elo.py > "$BASE/results_cross_ranking.txt" 2>&1
say "--- 决赛(交叉对局)Elo ---"; cat "$BASE/results_cross_ranking.txt" | tee -a "$LOG"

say "===== ALL DONE =====  普评->results_elo_ranking.txt  决赛->results_cross_ranking.txt"
date > "$BASE/PIPELINE_DONE"
