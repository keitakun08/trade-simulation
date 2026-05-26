#!/usr/bin/env bash
set -euo pipefail

if [ -z "${ANTHROPIC_API_KEY:-}" ]; then
    echo "❌ Error: ANTHROPIC_API_KEY is not set."
    echo "   Run: export ANTHROPIC_API_KEY='sk-ant-...'"
    exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="$SCRIPT_DIR/venv"

if [ ! -d "$VENV_DIR" ]; then
    echo "Creating virtual environment..."
    python3 -m venv "$VENV_DIR"
fi

source "$VENV_DIR/bin/activate"

echo "Installing requirements..."
pip install -q -r "$SCRIPT_DIR/requirements.txt"

python "$SCRIPT_DIR/src/stock_advisor.py" "$@"
