#!/usr/bin/env bash
# Review-stage hold. The historical experiment script remains available at
# commit fe69cd765333e1d1a1f2a324cea0b0fa59f0a246 for source inspection only.
set -euo pipefail
printf '%s\n' 'HOLD: generated-code execution disabled pending independent runtime-integrity review.' >&2
exit 78
