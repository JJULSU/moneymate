#!/bin/bash

# Activate virtual environment
source venv/bin/activate

# Keep Mac awake and run the bot
# -i: Prevent idle sleep
# -s: Prevent system sleep
echo "🚀 Starting MoneyMate Bot..."
echo "☕️ Keeping system awake (caffeinate applied)"
caffeinate -is python3 main.py
