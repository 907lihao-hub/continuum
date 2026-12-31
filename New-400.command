#!/bin/zsh
set -eu
cd "${0:A:h}"
echo "Continuum • 400 new tasks × 3 conditions • GPT-5.4 mini • paid API usage"
if [[ -z "${OPENAI_API_KEY:-}" ]]; then
  read -rs 'OPENAI_API_KEY?Paste your OpenAI API key (hidden) and press Return: '
  echo
fi
if [[ "$OPENAI_API_KEY" != sk-* || "$OPENAI_API_KEY" == *[[:space:]]* || "$OPENAI_API_KEY" == *...* || "$OPENAI_API_KEY" == *…* ]]; then
  echo "Expected a full OpenAI secret key starting with sk- without spaces or masking. No request sent."
  exit 1
fi
export OPENAI_API_KEY
run="new-400-$(date +%Y%m%d-%H%M%S)"
python3 experiments/run_experiment.py --condition all --model gpt-5.4-mini-2026-03-17 --n-tasks 500 --explanation-first --new-only --seed 42 --rates 0.75 4.50 --run-id "$run"
unset OPENAI_API_KEY
python3 experiments/analyze_results.py --run-id "$run"
echo "Refresh the dashboard and select $run under Experiment results."
