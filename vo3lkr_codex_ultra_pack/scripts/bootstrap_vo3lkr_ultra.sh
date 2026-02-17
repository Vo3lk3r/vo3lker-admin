#!/usr/bin/env bash
set -euo pipefail

echo "[1/4] Compliance check..."
python scripts/check_agent_compliance.py

echo "[2/4] Ensuring directories..."
mkdir -p reports state memory revenue tools

echo "[3/4] Creating placeholder files (if missing)..."
touch reports/.gitkeep state/.gitkeep memory/.gitkeep revenue/.gitkeep tools/.gitkeep

echo "[4/4] Done."
echo "Next: Run a task via TASK_TEMPLATE.md and tell Codex to follow GLOBAL_WORK_INSTRUCTION.md."
