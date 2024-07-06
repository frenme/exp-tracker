#!/bin/bash

echo "Setting up ML Experiment Tracker..."

# Check if Python 3.12+ is available
if ! command -v python3 &> /dev/null; then
    echo "Error: Python 3 is required but not installed."
    exit 1
fi

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install --upgrade pip
pip install -r requirements.txt

# Create directories
mkdir -p artifacts
mkdir -p logs

# Initialize database
python -c "from app.database import init_db; init_db()"

echo "Setup complete! To start the server, run:"
echo "source venv/bin/activate"
echo "python run_server.py"