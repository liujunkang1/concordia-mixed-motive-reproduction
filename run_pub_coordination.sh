#!/usr/bin/env bash
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="$HERE/concordia"

SCENARIO="${SCENARIO:-pub_coordination_mini}"
AGENT="${AGENT:-rational_agent}"
MODEL="${MODEL:-deepseek-chat}"
EMBEDDER="${EMBEDDER:-all-mpnet-base-v2}"
REPS="${REPS:-1}"
SEED="${SEED:-1}"

EXTRA=()
if [ "${SMOKE:-0}" = "1" ]; then
  EXTRA+=(--disable_language_model)
  echo ">> SMOKE mode: null model, no API calls, no cost."
else
  if [ -f "$HERE/.env" ]; then set -a; source "$HERE/.env"; set +a; fi
  : "${DEEPSEEK_API_KEY:?Set DEEPSEEK_API_KEY in $HERE/.env (copy from .env.example)}"
fi

mkdir -p "$HERE/results"
cd "$HERE/results"
export DEEPSEEK_USAGE_LOG="$HERE/results/usage.jsonl"
echo ">> SCENARIO=$SCENARIO AGENT=$AGENT MODEL=$MODEL EMBEDDER=$EMBEDDER REPS=$REPS SEED=$SEED"
PYTHONPATH="$REPO" PYTHONSAFEPATH=1 "$REPO/.venv/bin/python" \
  "$REPO/examples/modular/launch_one_scenario.py" \
  --agent="$AGENT" \
  --scenario="$SCENARIO" \
  --api_type=deepseek \
  --model="$MODEL" \
  --embedder="$EMBEDDER" \
  --num_repetitions_per_scenario="$REPS" \
  --seed="$SEED" \
  ${EXTRA[@]+"${EXTRA[@]}"}

echo ">> Done. Results (JSON + HTML log) written to: $HERE/results/"
