#!/bin/bash

echo "🎭 Starting Dreamsmith Standalone"
echo ""

# Check if we're in the project root
if [ ! -f "src/dreamsmith_standalone/main_chat_server.py" ]; then
    echo "❌ Error: Please run this script from the Dreamsmith project root"
    echo "   Current directory: $(pwd)"
    echo "   Expected files: src/dreamsmith_standalone/main_chat_server.py"
    exit 1
fi

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "❌ Error: Virtual environment not found"
    echo "   Please create it first:"
    echo "   python -m venv venv"
    echo "   source venv/bin/activate"
    echo "   pip install fastapi uvicorn aiohttp"
    exit 1
fi

# Activate virtual environment
echo "🔧 Activating virtual environment..."
source venv/bin/activate

# Check if required packages are installed
echo "📦 Checking dependencies..."
python -c "import fastapi, uvicorn, aiohttp" 2>/dev/null || {
    echo "❌ Missing dependencies. Installing..."
    pip install fastapi uvicorn aiohttp
}

# Check if Ollama is running
echo "🔍 Checking Ollama connection..."
python -c "
import asyncio
import sys
import os
sys.path.append('src/dreamsmith_standalone')
from ollama_client import test_ollama_connection

async def check():
    status = await test_ollama_connection()
    if not status['healthy']:
        print('❌ Ollama is not running or not accessible')
        print('   Please start Ollama: ollama serve')
        print('   Or check your OLLAMA_BASE_URL setting')
        sys.exit(1)
    else:
        print('✅ Ollama is running')
        print(f'   Available models: {len(status[\"available_models\"])}')
        print(f'   Default model: {status[\"default_model\"]}')

asyncio.run(check())
" || exit 1

# Create necessary directories
echo "📁 Creating directories..."
mkdir -p src/dreamsmith_standalone/storage/conversations
mkdir -p src/dreamsmith_standalone/logs
mkdir -p src/dreamsmith_standalone/config/summarizers

# Change to the standalone directory
cd src/dreamsmith_standalone

# Start the server
echo "🚀 Starting Dreamsmith Standalone server..."
echo "   Server will be available at: http://localhost:8003"
echo "   Press Ctrl+C to stop"
echo ""

python main_chat_server.py
