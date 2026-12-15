#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
tool="${1:?Specify tool}"
export PIP_DISABLE_PIP_VERSION_CHECK=1
export PROMPTFOO_DISABLE_TELEMETRY=1
export LITELLM_LOCAL_MODEL_COST_MAP=True
case "$tool" in
 crawl4ai|changedetection.io|ats-scrapers)
  python3 -m venv ".runtime/$tool"
  py=".runtime/$tool/bin/python"
  # ATS uses explicit scraper dependencies, not cloud-browser or stealth extras.
  if [[ "$tool" == ats-scrapers ]]; then
    "$py" -m pip install "./vendor/$tool" aiohttp beautifulsoup4 html2text
  else
    "$py" -m pip install "./vendor/$tool"
  fi
  "$py" -m pip check
  "$py" -m pip freeze > ".runtime/$tool/installed.txt"
  if [[ "$tool" == crawl4ai ]]; then "$py" -m playwright install chromium; fi
  ;;
 playwright-mcp)
  npm ci --prefix vendor/playwright-mcp --omit=dev --no-audit --no-fund
  node vendor/playwright-mcp/cli.js install-browser chromium
  ;;
 promptfoo)
  mkdir -p .runtime/promptfoo
  npm install --prefix .runtime/promptfoo --save-exact --no-audit --no-fund promptfoo@0.128.0
  ;;
 *) echo "Unknown tool" >&2; exit 2;;
esac
