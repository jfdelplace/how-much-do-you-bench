#!/usr/bin/env bash
# Run tasks against agent.yaml (or CONFIG=...) in one harbor job.
#   [TASKS=tasks-sim] [TMULT=0.45] [CONFIG=x.yaml] scripts/run.sh <label> [samples] [concurrency] [task ...]
#   TMULT shrinks the agent timeout: the grader runs the model ~2.5x slower than locally.
set -euo pipefail
cd "$(dirname "$0")/.."
GATEWAY_API_KEY="${GATEWAY_API_KEY:-$(sed -n "s/^GATEWAY_API_KEY *= *//p" .env | tr -d "\"'")}"
export GATEWAY_API_KEY
export PATH="$HOME/.local/bin:$PATH"
LABEL=${1:?label}; K=${2:-1}; N=${3:-4}; shift 3 || shift $#
GW="${GATEWAY_URL:-https://bench-llm.playground.dataminded.cloud/v1}"
export ANTHROPIC_BASE_URL="${GW%/v1}" CLAUDE_CODE_DISABLE_ADAPTIVE_THINKING=1 OPENAI_BASE_URL="$GW"
INC=(); for t in "$@"; do INC+=(-i "*$t"); done
JOB="${JOBPREFIX:-bench}-$LABEL-$(date +%m%d-%H%M%S)"
docker build -q -t hmdyb-task-base:1 tasks/base >/dev/null
MOUNTS='[{"type":"bind","source":"'"$PWD"'/agent","target":"/submission-src","read_only":true}]'
PYTHONPATH="$PWD" harbor run --config "${CONFIG:-agent.yaml}" -p "${TASKS:-tasks}" ${INC[@]+"${INC[@]}"} -k "$K" -n "$N" -o jobs --job-name "$JOB" -y -q --agent-timeout-multiplier "${TMULT:-1}" \
  --mounts "$MOUNTS" --ae SUBMISSION_LOCAL_DIR=/submission-src --ae GATEWAY_URL="$GW" \
  --ae GATEWAY_API_KEY="$GATEWAY_API_KEY" --ae ANTHROPIC_API_KEY="$GATEWAY_API_KEY" --ae OPENAI_API_KEY="$GATEWAY_API_KEY" || true
python3 scripts/summary.py "jobs/$JOB"
