#!/bin/zsh
set -eu
cd "${0:A:h}"
echo "Continuum • explanation first • 100 tasks × 3 conditions • GPT-5.4 mini • paid API usage"
if [[ -z "${OPENAI_API_KEY:-}" ]]; then
  read -rs 'OPENAI_API_KEY?Paste your OpenAI API key (hidden) and press Return: '
  echo
fi
if [[ "$OPENAI_API_KEY" != sk-* || "$OPENAI_API_KEY" == *[[:space:]]* || "$OPENAI_API_KEY" == *...* || "$OPENAI_API_KEY" == *…* ]]; then
  echo "Expected a full OpenAI secret key starting with sk- without spaces or masking. No request sent."
  exit 1
fi
export OPENAI_API_KEY
run="explanation-first-$(date +%Y%m%d-%H%M%S)"
python3 experiments/order_trial.py "$run"
unset OPENAI_API_KEY
echo "Refresh the dashboard and select $run under Experiment results."
