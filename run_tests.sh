#!/bin/bash
# Run all tests

echo "Running Remote Desktop Server Tests..."

# Activate virtual environment if it exists
if [ -d "venv" ]; then
    source venv/bin/activate
fi

# Run pytest
pytest tests/ -v --tb=short

echo ""
echo "Test run complete!"
