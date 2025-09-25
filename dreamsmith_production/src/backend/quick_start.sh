#!/bin/bash

# Dreamsmith Backend Quick Start Script
echo "🚀 Dreamsmith Backend Quick Start"
echo "================================="

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is required but not installed."
    exit 1
fi

# Check if pip is installed
if ! command -v pip3 &> /dev/null; then
    echo "❌ pip3 is required but not installed."
    exit 1
fi

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
echo "🔧 Activating virtual environment..."
source venv/bin/activate

# Install dependencies
echo "📥 Installing dependencies..."
pip install -r requirements.txt

# Check if .env exists
if [ ! -f ".env" ]; then
    echo "⚙️ Creating environment file..."
    cp env.example .env
    echo "📝 Please edit .env with your database credentials"
    echo "   - SUPABASE_URL: Your Supabase project URL"
    echo "   - SUPABASE_ANON_KEY: Your Supabase anonymous key"
    echo "   - SUPABASE_SERVICE_ROLE_KEY: Your Supabase service role key"
    echo "   - JWT_SECRET: A secret key for JWT tokens"
    echo "   - LLM_API_KEY: Your LLM provider API key"
    echo ""
    echo "💡 For local development, you can use:"
    echo "   SUPABASE_URL=postgresql://postgres:postgres@localhost:5432/dreamsmith"
    echo "   SUPABASE_ANON_KEY=local-dev-key"
    echo "   SUPABASE_SERVICE_ROLE_KEY=local-dev-key"
    echo ""
fi

# Check if Docker is available for local database
if command -v docker &> /dev/null; then
    echo "🐳 Docker detected. Would you like to start a local PostgreSQL database? (y/n)"
    read -r response
    if [[ "$response" =~ ^([yY][eE][sS]|[yY])$ ]]; then
        echo "🗄️ Starting local PostgreSQL database..."
        docker-compose up -d postgres
        
        echo "⏳ Waiting for database to be ready..."
        sleep 10
        
        echo "📝 Setting up database schema..."
        python setup_database.py
        
        echo "✅ Local database setup complete!"
    fi
else
    echo "💡 Docker not found. You can:"
    echo "   1. Install Docker and run this script again"
    echo "   2. Set up Supabase cloud database"
    echo "   3. Install PostgreSQL locally"
fi

echo ""
echo "🎉 Setup complete! Next steps:"
echo "   1. Edit .env with your database credentials"
echo "   2. Run: python start_server.py"
echo "   3. Visit: http://localhost:8000/docs"
echo ""
echo "📚 For detailed setup instructions, see: setup_instructions.md"
