#!/bin/zsh
set -eu
cd "${0:A:h}"
echo "Continuum • 400 archived tasks × neutral control only • GPT-5.4 mini • paid API usage"
if [[ -z "${OPENAI_API_KEY:-}" ]]; then
  read -rs 'OPENAI_API_KEY?Paste your OpenAI API key (hidden) and press Return: '
  echo
fi
if [[ "$OPENAI_API_KEY" != sk-* || "$OPENAI_API_KEY" == *[[:space:]]* || "$OPENAI_API_KEY" == *...* || "$OPENAI_API_KEY" == *…* ]]; then
  echo "Expected a full OpenAI secret key starting with sk- without spaces or masking. No request sent."
  exit 1
fi
export OPENAI_API_KEY
python3 experiments/neutral.py
unset OPENAI_API_KEY
python3 experiments/four_condition.py
