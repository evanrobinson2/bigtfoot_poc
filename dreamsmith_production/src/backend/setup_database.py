#!/usr/bin/env python3
"""
Database setup script for Dreamsmith backend.
This script helps set up the database schema and initial data.
"""
import asyncio
import asyncpg
import json
from app.config import settings


async def setup_database():
    """Set up the database schema and initial data."""
    print("🗄️ Setting up Dreamsmith database...")
    
    # Connect to PostgreSQL
    try:
        conn = await asyncpg.connect(
            host="localhost",
            port=5432,
            user="postgres",
            password="postgres",
            database="dreamsmith"
        )
        print("✅ Connected to PostgreSQL")
    except Exception as e:
        print(f"❌ Failed to connect to PostgreSQL: {e}")
        print("💡 Make sure PostgreSQL is running on localhost:5432")
        print("💡 Or update the connection details in this script")
        return
    
    try:
        # Read and execute schema
        with open('database/schema.sql', 'r') as f:
            schema_sql = f.read()
        
        print("📝 Executing database schema...")
        await conn.execute(schema_sql)
        print("✅ Database schema created successfully")
        
        # Verify tables were created
        tables = await conn.fetch("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'public'
            ORDER BY table_name
        """)
        
        print(f"📊 Created {len(tables)} tables:")
        for table in tables:
            print(f"   - {table['table_name']}")
        
        # Verify default data was inserted
        org_count = await conn.fetchval("SELECT COUNT(*) FROM organizations")
        user_count = await conn.fetchval("SELECT COUNT(*) FROM users")
        summarizer_count = await conn.fetchval("SELECT COUNT(*) FROM summarizers")
        
        print(f"📈 Default data inserted:")
        print(f"   - {org_count} organizations")
        print(f"   - {user_count} users")
        print(f"   - {summarizer_count} summarizers")
        
        print("🎉 Database setup complete!")
        
    except Exception as e:
        print(f"❌ Database setup failed: {e}")
    finally:
        await conn.close()


async def test_connection():
    """Test database connection."""
    print("🔍 Testing database connection...")
    
    try:
        conn = await asyncpg.connect(
            host="localhost",
            port=5432,
            user="postgres",
            password="postgres",
            database="dreamsmith"
        )
        
        # Test query
        result = await conn.fetchval("SELECT COUNT(*) FROM organizations")
        print(f"✅ Connection successful! Found {result} organizations")
        
        await conn.close()
        return True
        
    except Exception as e:
        print(f"❌ Connection failed: {e}")
        return False


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "test":
        asyncio.run(test_connection())
    else:
        asyncio.run(setup_database())
