#!/usr/bin/env bash
# Linux: run "bash start.sh" to install (only when needed) and run the application
cd "$(dirname "$0")" || exit 1

# use the first python that is new enough
for python in python3 python3.14 python3.13 python3.12 python3.11; do
  if "$python" -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>/dev/null; then
    exec "$python" setup/start.py
  fi
done

echo "Python 3.11 or newer is not found. Install it from your package manager or https://www.python.org/downloads/"
exit 1
