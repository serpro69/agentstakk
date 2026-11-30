#!/usr/bin/env bash
set -euo pipefail
here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
python=${KK_TEST_PYTHON:-python3}
if ! "$python" -I -c 'import sys; sys.exit(sys.version_info < (3, 11))'; then
  echo "test-kk.sh needs Python 3.11+; set KK_TEST_PYTHON (found $("$python" -V 2>&1))" >&2
  exit 1
fi
exec "$python" -I -B -m unittest discover -v -s "$here/kk"
