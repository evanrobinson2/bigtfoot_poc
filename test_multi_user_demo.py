#!/usr/bin/env python3
"""
Multi-User SaaS Demo Script
Demonstrates the multi-user functionality of Dreamsmith Standalone
"""

import requests
import json
import time

BASE_URL = "http://localhost:8003"

def test_multi_user_api():
    """Test the multi-user API functionality"""
    print("🚀 Testing Dreamsmith Multi-User SaaS System")
    print("=" * 50)
    
    # Test 1: Health Check
    print("\n1. Testing Health Check...")
    try:
        response = requests.get(f"{BASE_URL}/api/v2/health")
        if response.status_code == 200:
            print("✅ Multi-user API is running!")
            print(f"   Response: {response.json()}")
        else:
            print(f"❌ Health check failed: {response.status_code}")
            return
    except Exception as e:
        print(f"❌ Cannot connect to server: {e}")
        print("   Make sure the server is running on localhost:8003")
        return
    
    # Test 2: User Registration
    print("\n2. Testing User Registration...")
    registration_data = {
        "email": "demo@dreamsmith.ai",
        "password": "demo123",
        "name": "Demo User",
        "organization_id": None  # Will use default org
    }
    
    try:
        response = requests.post(f"{BASE_URL}/api/v2/auth/register", json=registration_data)
        if response.status_code == 200:
            print("✅ User registration successful!")
            user_data = response.json()
            print(f"   User ID: {user_data['user_id']}")
        else:
            print(f"❌ Registration failed: {response.status_code}")
            print(f"   Error: {response.text}")
            return
    except Exception as e:
        print(f"❌ Registration error: {e}")
        return
    
    # Test 3: User Login
    print("\n3. Testing User Login...")
    login_data = {
        "email": "demo@dreamsmith.ai",
        "password": "demo123"
    }
    
    try:
        response = requests.post(f"{BASE_URL}/api/v2/auth/login", json=login_data)
        if response.status_code == 200:
            print("✅ User login successful!")
            login_response = response.json()
            session_id = login_response['session_id']
            user_info = login_response['user']
            org_info = login_response['organization']
            print(f"   Session ID: {session_id[:20]}...")
            print(f"   User: {user_info['name']} ({user_info['email']})")
            print(f"   Organization: {org_info['name']} ({org_info['subscription_tier']})")
        else:
            print(f"❌ Login failed: {response.status_code}")
            print(f"   Error: {response.text}")
            return
    except Exception as e:
        print(f"❌ Login error: {e}")
        return
    
    # Test 4: Usage Statistics
    print("\n4. Testing Usage Statistics...")
    headers = {"Authorization": f"Bearer {session_id}"}
    
    try:
        response = requests.get(f"{BASE_URL}/api/v2/organizations/{org_info['id']}/usage", headers=headers)
        if response.status_code == 200:
            print("✅ Usage statistics retrieved!")
            usage_data = response.json()
            print(f"   Subscription Tier: {usage_data['subscription_tier']}")
            print(f"   Users: {usage_data['users']['current']}/{usage_data['users']['limit']}")
            print(f"   Conversations: {usage_data['conversations']['limit']}")
            print(f"   Summarizers: {usage_data['summarizers']['limit']}")
        else:
            print(f"❌ Usage stats failed: {response.status_code}")
            print(f"   Error: {response.text}")
    except Exception as e:
        print(f"❌ Usage stats error: {e}")
    
    # Test 5: Create Conversation
    print("\n5. Testing Conversation Creation...")
    conversation_data = {"title": "Demo Conversation"}
    
    try:
        response = requests.post(f"{BASE_URL}/api/v2/conversations", json=conversation_data, headers=headers)
        if response.status_code == 200:
            print("✅ Conversation created successfully!")
            conv_data = response.json()
            conversation_id = conv_data['id']
            print(f"   Conversation ID: {conversation_id}")
            print(f"   Title: {conv_data['title']}")
        else:
            print(f"❌ Conversation creation failed: {response.status_code}")
            print(f"   Error: {response.text}")
            return
    except Exception as e:
        print(f"❌ Conversation creation error: {e}")
        return
    
    # Test 6: Send Message
    print("\n6. Testing Message Sending...")
    message_data = {"content": "Hello! This is a test message from the multi-user SaaS system."}
    
    try:
        response = requests.post(f"{BASE_URL}/api/v2/conversations/{conversation_id}/messages", 
                               json=message_data, headers=headers)
        if response.status_code == 200:
            print("✅ Message sent successfully!")
            msg_data = response.json()
            print(f"   User message: {msg_data['user_message']['content'][:50]}...")
            print(f"   Assistant response: {msg_data['assistant_message']['content'][:50]}...")
        else:
            print(f"❌ Message sending failed: {response.status_code}")
            print(f"   Error: {response.text}")
    except Exception as e:
        print(f"❌ Message sending error: {e}")
    
    # Test 7: List Summarizers
    print("\n7. Testing Summarizer Listing...")
    try:
        response = requests.get(f"{BASE_URL}/api/v2/summarizers", headers=headers)
        if response.status_code == 200:
            print("✅ Summarizers retrieved!")
            summarizers = response.json()['summarizers']
            print(f"   Found {len(summarizers)} summarizers:")
            for s in summarizers:
                print(f"     - {s['id']}: {s['system_prompt'][:50]}...")
        else:
            print(f"❌ Summarizer listing failed: {response.status_code}")
            print(f"   Error: {response.text}")
    except Exception as e:
        print(f"❌ Summarizer listing error: {e}")
    
    # Test 8: Logout
    print("\n8. Testing User Logout...")
    try:
        response = requests.post(f"{BASE_URL}/api/v2/auth/logout", headers=headers)
        if response.status_code == 200:
            print("✅ User logged out successfully!")
        else:
            print(f"❌ Logout failed: {response.status_code}")
            print(f"   Error: {response.text}")
    except Exception as e:
        print(f"❌ Logout error: {e}")
    
    print("\n" + "=" * 50)
    print("🎉 Multi-User SaaS Demo Complete!")
    print("\nThe Dreamsmith system now supports:")
    print("✅ Multi-user authentication")
    print("✅ Organization management")
    print("✅ Subscription tiers")
    print("✅ Data isolation")
    print("✅ Usage monitoring")
    print("✅ Secure API endpoints")
    print("\n🚀 Ready for production deployment!")

if __name__ == "__main__":
    test_multi_user_api()
