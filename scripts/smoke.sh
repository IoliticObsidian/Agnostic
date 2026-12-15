#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PROMPTFOO_DISABLE_TELEMETRY=1
export LITELLM_LOCAL_MODEL_COST_MAP=True
case "${1:?Specify tool}" in
 crawl4ai) .runtime/crawl4ai/bin/python tests/crawl_smoke.py;;
 changedetection.io) .runtime/changedetection.io/bin/changedetection.io --version | grep -F '0.71.3';;
 ats-scrapers) .runtime/ats-scrapers/bin/python tests/ats_smoke.py;;
 playwright-mcp) python3 tests/mcp_smoke.py;;
 promptfoo) .runtime/promptfoo/node_modules/.bin/promptfoo eval -c tests/promptfooconfig.yaml --no-cache --output .runtime/promptfoo/eval.json;;
 *) exit 2;;
esac
