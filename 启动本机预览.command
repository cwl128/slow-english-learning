#!/bin/zsh
cd "${0:A:h}"
if [[ -x .speech-venv/bin/python ]]; then
  .speech-venv/bin/python speech/local_server.py --port 8010
elif [[ -x /Users/cwl/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3 ]]; then
  /Users/cwl/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3 speech/local_server.py --port 8010
else
  python3 speech/local_server.py --port 8010
fi
