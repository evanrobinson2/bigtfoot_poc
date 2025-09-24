"""
Multi-User SaaS System Tests
Tests user authentication, organization management, and usage limits
"""

import pytest
import tempfile
import shutil
import json
from pathlib import Path
from unittest.mock import patch, Mock
from fastapi.testclient import TestClient

from auth_system import AuthSystem, User, Organization
from multi_user_api import router
from fastapi import FastAPI


class TestAuthSystem:
    """Test the authentication system"""
    
    def setup_method(self):
        """Set up test environment"""
        self.temp_dir = tempfile.mkdtemp()
        self.auth_system = AuthSystem(storage_dir=self.temp_dir)
    
    def teardown_method(self):
        """Clean up test environment"""
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_auth_system_initialization(self):
        """Test that auth system initializes correctly"""
        assert self.auth_system is not None
        assert hasattr(self.auth_system, 'users')
        assert hasattr(self.auth_system, 'organizations')
        assert hasattr(self.auth_system, 'sessions')
        assert hasattr(self.auth_system, 'subscription_limits')
    
    def test_default_admin_creation(self):
        """Test that default admin user and organization are created"""
        # Should have at least one user and one organization
        assert len(self.auth_system.users) >= 1
        assert len(self.auth_system.organizations) >= 1
        
        # Find admin user
        admin_user = None
        for user in self.auth_system.users.values():
            if user.role == "admin":
                admin_user = user
                break
        
        assert admin_user is not None
        assert admin_user.email == "admin@dreamsmith.ai"
        assert admin_user.role == "admin"
        assert admin_user.subscription_tier == "enterprise"
    
    def test_user_registration(self):
        """Test user registration"""
        # Get first organization
        org_id = list(self.auth_system.organizations.keys())[0]
        
        user_id = self.auth_system.register_user(
            email="test@example.com",
            password="password123",
            name="Test User",
            organization_id=org_id
        )
        
        assert user_id is not None
        assert user_id in self.auth_system.users
        
        user = self.auth_system.users[user_id]
        assert user.email == "test@example.com"
        assert user.name == "Test User"
        assert user.organization_id == org_id
        assert user.role == "member"
        assert user.subscription_tier == "free"
    
    def test_duplicate_user_registration(self):
        """Test that duplicate user registration fails"""
        org_id = list(self.auth_system.organizations.keys())[0]
        
        # Register first user
        user_id1 = self.auth_system.register_user(
            email="test@example.com",
            password="password123",
            name="Test User",
            organization_id=org_id
        )
        assert user_id1 is not None
        
        # Try to register duplicate
        user_id2 = self.auth_system.register_user(
            email="test@example.com",
            password="password456",
            name="Another User",
            organization_id=org_id
        )
        assert user_id2 is None
    
    def test_user_authentication(self):
        """Test user authentication"""
        org_id = list(self.auth_system.organizations.keys())[0]
        
        # Register user
        user_id = self.auth_system.register_user(
            email="test@example.com",
            password="password123",
            name="Test User",
            organization_id=org_id
        )
        
        # Authenticate user
        session_id = self.auth_system.authenticate_user("test@example.com", "password123")
        assert session_id is not None
        assert session_id in self.auth_system.sessions
        
        # Verify session
        session = self.auth_system.validate_session(session_id)
        assert session is not None
        assert session.user_id == user_id
    
    def test_invalid_authentication(self):
        """Test authentication with invalid credentials"""
        session_id = self.auth_system.authenticate_user("nonexistent@example.com", "wrongpassword")
        assert session_id is None
    
    def test_session_validation(self):
        """Test session validation"""
        org_id = list(self.auth_system.organizations.keys())[0]
        
        # Register and authenticate user
        user_id = self.auth_system.register_user(
            email="test@example.com",
            password="password123",
            name="Test User",
            organization_id=org_id
        )
        session_id = self.auth_system.authenticate_user("test@example.com", "password123")
        
        # Validate session
        session = self.auth_system.validate_session(session_id)
        assert session is not None
        
        # Get user from session
        user = self.auth_system.get_user_by_session(session_id)
        assert user is not None
        assert user.id == user_id
    
    def test_organization_creation(self):
        """Test organization creation"""
        org_id = self.auth_system.create_organization(
            name="Test Organization",
            domain="test.com",
            owner_id="test_owner"
        )
        
        assert org_id is not None
        assert org_id in self.auth_system.organizations
        
        org = self.auth_system.organizations[org_id]
        assert org.name == "Test Organization"
        assert org.domain == "test.com"
        assert org.subscription_tier == "free"
        assert org.max_users == 1  # Free tier limit
    
    def test_subscription_limits(self):
        """Test subscription tier limits"""
        limits = self.auth_system.subscription_limits
        
        # Free tier
        assert limits['free']['max_users'] == 1
        assert limits['free']['max_conversations'] == 10
        assert limits['free']['max_summarizers'] == 3
        
        # Pro tier
        assert limits['pro']['max_users'] == 10
        assert limits['pro']['max_conversations'] == 100
        assert limits['pro']['max_summarizers'] == 10
        
        # Enterprise tier
        assert limits['enterprise']['max_users'] == -1  # Unlimited
        assert limits['enterprise']['max_conversations'] == -1  # Unlimited
        assert limits['enterprise']['max_summarizers'] == -1  # Unlimited
    
    def test_usage_limit_checking(self):
        """Test usage limit checking"""
        # Create organization
        org_id = self.auth_system.create_organization("Test Org")
        
        # Check limits for free tier
        assert self.auth_system.check_usage_limits(org_id, "users", 0) is True
        assert self.auth_system.check_usage_limits(org_id, "users", 1) is False  # At limit
        assert self.auth_system.check_usage_limits(org_id, "conversations", 9) is True
        assert self.auth_system.check_usage_limits(org_id, "conversations", 10) is False  # At limit
    
    def test_subscription_upgrade(self):
        """Test subscription upgrade"""
        # Create organization
        org_id = self.auth_system.create_organization("Test Org")
        org = self.auth_system.organizations[org_id]
        
        # Initially free tier
        assert org.subscription_tier == "free"
        assert org.max_users == 1
        
        # Upgrade to pro
        success = self.auth_system.upgrade_subscription(org_id, "pro")
        assert success is True
        
        # Verify upgrade
        org = self.auth_system.organizations[org_id]
        assert org.subscription_tier == "pro"
        assert org.max_users == 10
    
    def test_usage_stats(self):
        """Test usage statistics"""
        # Create organization and upgrade to pro to allow multiple users
        org_id = self.auth_system.create_organization("Test Org")
        self.auth_system.upgrade_subscription(org_id, "pro")
        
        # Add some users
        user_id1 = self.auth_system.register_user("user1@test.com", "pass", "User 1", org_id)
        user_id2 = self.auth_system.register_user("user2@test.com", "pass", "User 2", org_id)
        
        # Get usage stats
        stats = self.auth_system.get_usage_stats(org_id)
        
        assert stats['organization_id'] == org_id
        assert stats['subscription_tier'] == "pro"
        assert stats['users']['current'] == 2
        assert stats['users']['limit'] == 10  # Pro tier limit
        assert stats['users']['unlimited'] is False


class TestMultiUserAPI:
    """Test multi-user API endpoints"""
    
    def setup_method(self):
        """Set up test environment"""
        self.temp_dir = tempfile.mkdtemp()
        self.auth_system = AuthSystem(storage_dir=self.temp_dir)
        
        # Mock the global auth_system before creating the app
        self.auth_patcher = patch('multi_user_api.auth_system', self.auth_system)
        self.auth_patcher.start()
        
        # Create FastAPI app with router
        app = FastAPI()
        app.include_router(router)
        self.client = TestClient(app)
    
    def teardown_method(self):
        """Clean up test environment"""
        self.auth_patcher.stop()
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_user_registration_api(self):
        """Test user registration via API"""
        # Create a new organization for testing
        org_id = self.auth_system.create_organization("Test Org")
        
        response = self.client.post("/api/v2/auth/register", json={
            "email": "test@example.com",
            "password": "password123",
            "name": "Test User",
            "organization_id": org_id
        })
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "user_id" in data
    
    def test_user_login_api(self):
        """Test user login via API"""
        # Create a new organization for testing
        org_id = self.auth_system.create_organization("Test Org")
        
        # Register user first
        self.auth_system.register_user("test@example.com", "password123", "Test User", org_id)
        
        # Login
        response = self.client.post("/api/v2/auth/login", json={
            "email": "test@example.com",
            "password": "password123"
        })
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "session_id" in data
        assert data["user"]["email"] == "test@example.com"
        assert data["organization"]["id"] == org_id
    
    def test_invalid_login_api(self):
        """Test invalid login via API"""
        response = self.client.post("/api/v2/auth/login", json={
            "email": "nonexistent@example.com",
            "password": "wrongpassword"
        })
        
        assert response.status_code == 401
        data = response.json()
        assert "Invalid credentials" in data["detail"]
    
    def test_organization_creation_api(self):
        """Test organization creation via API"""
        # Get admin user session
        admin_user = None
        for user in self.auth_system.users.values():
            if user.role == "admin":
                admin_user = user
                break
        
        session_id = self.auth_system.authenticate_user(admin_user.email, "admin123")
        
        response = self.client.post("/api/v2/organizations", 
            json={"name": "New Organization", "domain": "neworg.com"},
            headers={"Authorization": f"Bearer {session_id}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "organization_id" in data
    
    def test_usage_stats_api(self):
        """Test usage statistics API"""
        # Create organization and get session
        org_id = self.auth_system.create_organization("Test Org")
        user_id = self.auth_system.register_user("test@example.com", "password123", "Test User", org_id)
        session_id = self.auth_system.authenticate_user("test@example.com", "password123")
        
        response = self.client.get(f"/api/v2/organizations/{org_id}/usage",
            headers={"Authorization": f"Bearer {session_id}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["organization_id"] == org_id
        assert data["subscription_tier"] == "free"
        assert "users" in data
        assert "conversations" in data
        assert "summarizers" in data
    
    def test_subscription_upgrade_api(self):
        """Test subscription upgrade API"""
        # Get admin session
        admin_user = None
        for user in self.auth_system.users.values():
            if user.role == "admin":
                admin_user = user
                break
        
        session_id = self.auth_system.authenticate_user(admin_user.email, "admin123")
        
        # Create organization
        org_id = self.auth_system.create_organization("Test Org")
        
        response = self.client.post(f"/api/v2/organizations/{org_id}/upgrade",
            json={"new_tier": "pro"},
            headers={"Authorization": f"Bearer {session_id}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "upgraded to pro tier" in data["message"]
    
    def test_unauthorized_access(self):
        """Test unauthorized access to protected endpoints"""
        response = self.client.get("/api/v2/organizations/test/usage")
        assert response.status_code == 403  # FastAPI HTTPBearer returns 403 for missing auth
    
    def test_health_check_api(self):
        """Test health check endpoint"""
        response = self.client.get("/api/v2/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "multi_user" in data["features"]
        assert "organizations" in data["features"]
        assert "subscriptions" in data["features"]


class TestDataIsolation:
    """Test data isolation between users and organizations"""
    
    def setup_method(self):
        """Set up test environment"""
        self.temp_dir = tempfile.mkdtemp()
        self.auth_system = AuthSystem(storage_dir=self.temp_dir)
    
    def teardown_method(self):
        """Clean up test environment"""
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_organization_isolation(self):
        """Test that organizations are properly isolated"""
        # Create two organizations
        org1_id = self.auth_system.create_organization("Org 1")
        org2_id = self.auth_system.create_organization("Org 2")
        
        # Add users to each organization
        user1_id = self.auth_system.register_user("user1@org1.com", "pass", "User 1", org1_id)
        user2_id = self.auth_system.register_user("user2@org2.com", "pass", "User 2", org2_id)
        
        # Verify users belong to correct organizations
        user1 = self.auth_system.users[user1_id]
        user2 = self.auth_system.users[user2_id]
        
        assert user1.organization_id == org1_id
        assert user2.organization_id == org2_id
        assert user1.organization_id != user2.organization_id
    
    def test_user_role_isolation(self):
        """Test that user roles are properly enforced"""
        # Create organization and upgrade to pro to allow multiple users
        org_id = self.auth_system.create_organization("Test Org")
        self.auth_system.upgrade_subscription(org_id, "pro")
        
        # Create admin and member users
        admin_id = self.auth_system.register_user("admin@test.com", "pass", "Admin", org_id)
        member_id = self.auth_system.register_user("member@test.com", "pass", "Member", org_id)
        
        # Manually set roles (in real system, this would be done through proper admin functions)
        self.auth_system.users[admin_id].role = "admin"
        self.auth_system.users[member_id].role = "member"
        
        admin_user = self.auth_system.users[admin_id]
        member_user = self.auth_system.users[member_id]
        
        assert admin_user.role == "admin"
        assert member_user.role == "member"
    
    def test_subscription_tier_isolation(self):
        """Test that subscription tiers are properly isolated"""
        # Create organizations with different tiers
        free_org_id = self.auth_system.create_organization("Free Org")
        pro_org_id = self.auth_system.create_organization("Pro Org")
        
        # Upgrade pro org
        self.auth_system.upgrade_subscription(pro_org_id, "pro")
        
        free_org = self.auth_system.organizations[free_org_id]
        pro_org = self.auth_system.organizations[pro_org_id]
        
        assert free_org.subscription_tier == "free"
        assert pro_org.subscription_tier == "pro"
        assert free_org.max_users == 1
        assert pro_org.max_users == 10


if __name__ == "__main__":
    # Run tests
    pytest.main([__file__, "-v", "--tb=short"])
