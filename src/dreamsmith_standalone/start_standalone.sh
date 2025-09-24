#!/bin/bash

echo "🎭 Starting Dreamsmith Standalone"
echo ""

# Check if we're in the right directory
if [ ! -f "main_chat_server.py" ]; then
    echo "❌ Error: Please run this script from the dreamsmith_standalone directory"
    echo "   cd src/dreamsmith_standalone"
    echo "   ./start_standalone.sh"
    exit 1
fi

# Check if virtual environment exists
if [ ! -d "../../venv" ]; then
    echo "❌ Error: Virtual environment not found"
    echo "   Please run from the project root:"
    echo "   python -m venv venv"
    echo "   source venv/bin/activate"
    echo "   pip install -r requirements.txt"
    exit 1
fi

# Activate virtual environment
echo "🔧 Activating virtual environment..."
source ../../venv/bin/activate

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
mkdir -p storage/conversations logs config/summarizers

# Start the server
echo "🚀 Starting Dreamsmith Standalone server..."
echo "   Server will be available at: http://localhost:8003"
echo "   Press Ctrl+C to stop"
echo ""

python main_chat_server.py
