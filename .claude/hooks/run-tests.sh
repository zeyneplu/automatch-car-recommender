#!/usr/bin/env bash
# Claude Code Stop hook: a turn may not end while the test suite is failing.
#
#   exit 0 -> tests pass (or the gate cannot run), the turn may end
#   exit 2 -> tests fail; the failing output on stderr is fed back to Claude
#
# Reads the hook's JSON from stdin and exits 0 at once when stop_hook_active is
# true, so a failing suite can force at most one continuation and never loops.
set -u

input=""
if [ ! -t 0 ]; then
  input="$(cat)"
fi
if printf '%s' "$input" | grep -Eq '"stop_hook_active"[[:space:]]*:[[:space:]]*true'; then
  exit 0
fi

cd "${CLAUDE_PROJECT_DIR:-$(cd "$(dirname "$0")/../.." && pwd)}" || exit 0

# Prefer the project's virtualenv, fall back to whatever python is on PATH.
python=""
for candidate in .venv/bin/python venv/bin/python python3 python; do
  if command -v "$candidate" >/dev/null 2>&1 && "$candidate" -c "import pytest" >/dev/null 2>&1; then
    python="$candidate"
    break
  fi
done
if [ -z "$python" ]; then
  # Not a test failure: do not trap the session, but say so.
  echo "run-tests.sh: pytest not installed (pip install -r requirements-dev.txt); test gate skipped." >&2
  exit 0
fi

# Stay well inside the hook's 120s timeout.
output="$(timeout 100 "$python" -m pytest -q -x --no-header -p no:cacheprovider 2>&1)"
status=$?

if [ "$status" -eq 0 ]; then
  exit 0
fi
{
  if [ "$status" -eq 124 ]; then
    echo "Test gate: the test suite did not finish within 100s."
  else
    echo "Test gate: tests are failing (pytest exit $status). Fix them before ending the turn."
  fi
  printf '%s\n' "$output" | tail -n 60
} >&2
exit 2
