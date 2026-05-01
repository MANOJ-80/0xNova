#!/bin/bash
set -e

# Load python environment
if [ ! -d "venv" ]; then
    echo "Virtual environment not found. Please run setup first."
    exit 1
fi
source venv/bin/activate

# Start the FastAPI proxy in the background
PYTHONPATH=. uvicorn src.api.server:app --host 0.0.0.0 --port 4000 &
PROXY_PID=$!

# Give it a second to spin up
sleep 2

echo "Starting Streamlit Demo UI..."
# Start the Streamlit app
PYTHONPATH=. streamlit run demo/app.py

# Cleanup on exit
trap "kill $PROXY_PID" EXIT
