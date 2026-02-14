#!/bin/bash

CREATE_VENV="{{ cookiecutter.create_venv }}"

if [ "$CREATE_VENV" = "yes" ]; then
    echo ""
    echo "🚀 Starting post-generation setup (Virtual Environment)..."

    # 1. Check if uv is installed
    if ! command -v uv &> /dev/null
    then
        echo "🔍 uv not found. Attempting to install uv via pip..."
        if command -v pip3 &> /dev/null; then
            pip3 install uv
        elif command -v pip &> /dev/null; then
            pip install uv
        else
            echo "❌ pip not found. Please install uv manually: https://github.com/astral-sh/uv"
            exit 1
        fi
        echo "✅ uv installed successfully."
    else
        echo "✅ uv is already installed."
    fi

    # 2. Run uv sync
    echo "📦 Synchronizing dependencies with uv sync..."
    # Unset VIRTUAL_ENV to avoid warnings from the parent environment
    unset VIRTUAL_ENV
    if uv sync; then
        echo "✅ Environment setup completed successfully."
        echo ""
        echo "To get started, run:"
        echo "----------------------------------------------------------------"
        echo "  cd \"{{ cookiecutter.project_slug }}\" && source .venv/bin/activate"
        echo "----------------------------------------------------------------"
    else
        echo "❌ uv sync failed. Please check the errors above."
        exit 1
    fi
else
    echo ""
    echo "⏭️ Skipping virtual environment creation as requested."
    echo "To set up manually, run:"
    echo "----------------------------------------------------------------"
    echo "  cd \"{{ cookiecutter.project_slug }}\" && uv sync"
    echo "----------------------------------------------------------------"
fi
