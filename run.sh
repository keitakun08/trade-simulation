#!/usr/bin/env bash
set -euo pipefail

if [ -z "${ANTHROPIC_API_KEY:-}" ]; then
    echo "❌ Error: ANTHROPIC_API_KEY is not set."
    echo "   Run: export ANTHROPIC_API_KEY='sk-ant-...'"
    exit 1
fi

# Parse --mode argument to determine if FMP key is needed
_MODE="both"
_prev_arg=""
for _arg in "$@"; do
    if [ "$_prev_arg" = "--mode" ]; then
        _MODE="$_arg"
    fi
    case "$_arg" in
        --mode=hidden) _MODE="hidden" ;;
        --mode=benchmark) _MODE="benchmark" ;;
        --mode=both) _MODE="both" ;;
    esac
    _prev_arg="$_arg"
done

if [[ "$_MODE" == "hidden" || "$_MODE" == "both" ]]; then
    if [ -z "${FMP_API_KEY:-}" ]; then
        echo "❌ Error: FMP_API_KEY is not set (required for hidden gems mode)."
        echo "   Get a free key at: https://financialmodelingprep.com/developer/docs"
        echo "   Run: export FMP_API_KEY='your-key-here'"
        exit 1
    fi
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="$SCRIPT_DIR/venv"

if [ ! -d "$VENV_DIR" ]; then
    echo "Creating virtual environment..."
    python3 -m venv "$VENV_DIR"
fi

source "$VENV_DIR/bin/activate"

SENTINEL="$VENV_DIR/.deps_installed"
if [ ! -f "$SENTINEL" ] || [ "$SCRIPT_DIR/requirements.txt" -nt "$SENTINEL" ]; then
    echo "Installing requirements..."
    pip install -q -r "$SCRIPT_DIR/requirements.txt"
    touch "$SENTINEL"
fi

python "$SCRIPT_DIR/src/stock_advisor.py" "$@"
