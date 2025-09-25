# Database Setup Instructions

## 🚀 Quick Start Options

### Option 1: Supabase Cloud (Recommended for Production)

1. **Create Supabase Project**:
   - Go to [supabase.com](https://supabase.com)
   - Sign up/login and create a new project
   - Wait for the project to be ready (2-3 minutes)

2. **Get Your Keys**:
   - Go to "Settings" → "API"
   - Copy your `Project URL` (e.g., `https://your-project.supabase.co`)
   - Copy your `anon public` key
   - Copy your `service_role` key

3. **Run the Schema**:
   - Go to "SQL Editor" in your Supabase dashboard
   - Copy the entire contents of `database/schema.sql`
   - Paste and click "Run" to execute

4. **Configure Environment**:
   ```bash
   cp env.example .env
   # Edit .env with your Supabase credentials
   ```

### Option 2: Local Development with Docker

1. **Start Local Database**:
   ```bash
   # Start PostgreSQL with Docker
   docker-compose up -d postgres
   
   # Wait for database to be ready
   sleep 10
   ```

2. **Setup Database Schema**:
   ```bash
   # Install asyncpg if not already installed
   pip install asyncpg
   
   # Run the setup script
   python setup_database.py
   ```

3. **Configure Environment**:
   ```bash
   cp env.example .env
   # Edit .env with local database settings
   ```

### Option 3: Local PostgreSQL (Manual)

1. **Install PostgreSQL**:
   ```bash
   # macOS
   brew install postgresql
   brew services start postgresql
   
   # Ubuntu/Debian
   sudo apt-get install postgresql postgresql-contrib
   sudo systemctl start postgresql
   ```

2. **Create Database**:
   ```bash
   # Connect to PostgreSQL
   psql -U postgres
   
   # Create database
   CREATE DATABASE dreamsmith;
   \q
   ```

3. **Run Schema**:
   ```bash
   # Execute schema
   psql -U postgres -d dreamsmith -f database/schema.sql
   ```

4. **Configure Environment**:
   ```bash
   cp env.example .env
   # Edit .env with local database settings
   ```

## 🔧 Environment Configuration

After setting up the database, configure your `.env` file:

```bash
# Supabase Configuration (for cloud)
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_ANON_KEY=your-anon-key
SUPABASE_SERVICE_ROLE_KEY=your-service-role-key

# OR Local Database Configuration
SUPABASE_URL=postgresql://postgres:postgres@localhost:5432/dreamsmith
SUPABASE_ANON_KEY=local-dev-key
SUPABASE_SERVICE_ROLE_KEY=local-dev-key

# Authentication
JWT_SECRET=your-jwt-secret-key
JWT_ALGORITHM=HS256
JWT_EXPIRATION_HOURS=24

# LLM Configuration
LLM_PROVIDER=ollama
LLM_API_KEY=your-api-key
LLM_BASE_URL=http://localhost:11434/v1
LLM_MODEL=llama3.2:latest

# Application
ENVIRONMENT=development
LOG_LEVEL=INFO
CORS_ORIGINS=http://localhost:3000,http://localhost:5173
```

## 🧪 Test Database Connection

```bash
# Test the connection
python setup_database.py test
```

## 🚀 Start the Backend

```bash
# Start the FastAPI server
python start_server.py
```

## 📊 Verify Setup

1. **Check API Health**:
   ```bash
   curl http://localhost:8000/health
   ```

2. **View API Documentation**:
   - Open http://localhost:8000/docs in your browser

3. **Test Database**:
   ```bash
   # Test database connection
   python setup_database.py test
   ```

## 🐛 Troubleshooting

### Common Issues

1. **Connection Refused**:
   - Make sure PostgreSQL is running
   - Check port 5432 is available
   - Verify connection details in `.env`

2. **Permission Denied**:
   - Check PostgreSQL user permissions
   - Ensure database exists
   - Verify password is correct

3. **Schema Errors**:
   - Check PostgreSQL version (15+ recommended)
   - Ensure extensions are available
   - Verify SQL syntax

### Debug Commands

```bash
# Check PostgreSQL status
brew services list | grep postgresql  # macOS
sudo systemctl status postgresql      # Linux

# Check database connection
psql -U postgres -d dreamsmith -c "SELECT version();"

# List tables
psql -U postgres -d dreamsmith -c "\dt"
```

## 📚 Next Steps

Once the database is set up:

1. **Start the backend**: `python start_server.py`
2. **Test the API**: Visit http://localhost:8000/docs
3. **Create your first chat**: Use the API endpoints
4. **Set up the frontend**: Build the React/Chakra UI

## 🔗 Useful Links

- [Supabase Documentation](https://supabase.com/docs)
- [PostgreSQL Documentation](https://www.postgresql.org/docs/)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [Docker Compose Documentation](https://docs.docker.com/compose/)
