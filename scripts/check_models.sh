#!/usr/bin/env bash
# Lists the two models of the article on your GMI Cloud account. Needs GMI_API_KEY in the environment.
set -euo pipefail
curl -s --max-time 40 https://api.gmi-serving.com/v1/models -H "Authorization: Bearer ${GMI_API_KEY:?export GMI_API_KEY first}" \
  | jq -r '.data[] | select(.id == "Qwen/Qwen4-Max" or .id == "zai-org/GLM-5.4") | "\(.id)  context \(.context_length)"'
