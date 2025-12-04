#!/bin/bash
# Remote Desktop Server Startup Script

echo "Starting Remote Desktop Server..."

# Activate virtual environment if it exists
if [ -d "venv" ]; then
    source venv/bin/activate
fi

# Set PYTHONPATH to include current directory
export PYTHONPATH="${PYTHONPATH}:$(pwd)"

# Run server
python3 src/server/main.py "$@"
