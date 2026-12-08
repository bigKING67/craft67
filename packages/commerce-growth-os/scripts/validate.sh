#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHONDONTWRITEBYTECODE=1 python3 -B "$ROOT/scripts/mutation_check.py"
exec python3 -B "$ROOT/tooling/validation/validate_repo.py"
