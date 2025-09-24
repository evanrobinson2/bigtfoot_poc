"""
Multi-User Authentication System for Dreamsmith SaaS
Handles user authentication, authorization, and session management
"""

import hashlib
import secrets
import time
from datetime import datetime, timedelta
from typing import Optional, Dict, List, Set
from dataclasses import dataclass, asdict
from pathlib import Path
import json
import logging

logger = logging.getLogger(__name__)


@dataclass
class User:
    """User data model"""
    id: str
    email: str
    password_hash: str
    name: str
    organization_id: str
    role: str  # 'admin', 'member', 'viewer'
    subscription_tier: str  # 'free', 'pro', 'enterprise'
    created_at: float
    last_login: Optional[float] = None
    is_active: bool = True
    metadata: Dict = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


@dataclass
class Organization:
    """Organization data model"""
    id: str
    name: str
    domain: Optional[str]
    subscription_tier: str
    max_users: int
    max_conversations: int
    max_summarizers: int
    created_at: float
    owner_id: str
    settings: Dict = None
    
    def __post_init__(self):
        if self.settings is None:
            self.settings = {}


@dataclass
class Session:
    """Session data model"""
    session_id: str
    user_id: str
    organization_id: str
    created_at: float
    expires_at: float
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None


class AuthSystem:
    """Multi-user authentication and authorization system"""
    
    def __init__(self, storage_dir: str = "./storage"):
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        
        # In-memory storage (would be database in production)
        self.users: Dict[str, User] = {}
        self.organizations: Dict[str, Organization] = {}
        self.sessions: Dict[str, Session] = {}
        
        # Subscription tier limits
        self.subscription_limits = {
            'free': {
                'max_users': 1,
                'max_conversations': 10,
                'max_summarizers': 3,
                'api_calls_per_day': 100
            },
            'pro': {
                'max_users': 10,
                'max_conversations': 100,
                'max_summarizers': 10,
                'api_calls_per_day': 1000
            },
            'enterprise': {
                'max_users': -1,  # Unlimited
                'max_conversations': -1,  # Unlimited
                'max_summarizers': -1,  # Unlimited
                'api_calls_per_day': -1  # Unlimited
            }
        }
        
        self._load_data()
        self._create_default_admin()
    
    def _load_data(self):
        """Load users and organizations from disk"""
        try:
            # Load users
            users_file = self.storage_dir / "users.json"
            if users_file.exists():
                with open(users_file, 'r') as f:
                    users_data = json.load(f)
                    for user_data in users_data:
                        user = User(**user_data)
                        self.users[user.id] = user
            
            # Load organizations
            orgs_file = self.storage_dir / "organizations.json"
            if orgs_file.exists():
                with open(orgs_file, 'r') as f:
                    orgs_data = json.load(f)
                    for org_data in orgs_data:
                        org = Organization(**org_data)
                        self.organizations[org.id] = org
            
            logger.info(f"Loaded {len(self.users)} users and {len(self.organizations)} organizations")
            
        except Exception as e:
            logger.error(f"Failed to load auth data: {e}")
    
    def _save_data(self):
        """Save users and organizations to disk"""
        try:
            # Save users
            users_file = self.storage_dir / "users.json"
            with open(users_file, 'w') as f:
                json.dump([asdict(user) for user in self.users.values()], f, indent=2)
            
            # Save organizations
            orgs_file = self.storage_dir / "organizations.json"
            with open(orgs_file, 'w') as f:
                json.dump([asdict(org) for org in self.organizations.values()], f, indent=2)
            
            logger.info("Auth data saved successfully")
            
        except Exception as e:
            logger.error(f"Failed to save auth data: {e}")
    
    def _create_default_admin(self):
        """Create default admin user and organization if none exist"""
        if not self.users and not self.organizations:
            # Create default organization
            org_id = self._generate_id()
            org = Organization(
                id=org_id,
                name="Default Organization",
                domain=None,
                subscription_tier="enterprise",
                max_users=-1,
                max_conversations=-1,
                max_summarizers=-1,
                created_at=time.time(),
                owner_id=""
            )
            self.organizations[org_id] = org
            
            # Create default admin user
            user_id = self._generate_id()
            admin_user = User(
                id=user_id,
                email="admin@dreamsmith.ai",
                password_hash=self._hash_password("admin123"),
                name="System Administrator",
                organization_id=org_id,
                role="admin",
                subscription_tier="enterprise",
                created_at=time.time()
            )
            self.users[user_id] = admin_user
            
            # Update org owner
            org.owner_id = user_id
            
            self._save_data()
            logger.info("Created default admin user and organization")
    
    def _generate_id(self) -> str:
        """Generate a unique ID"""
        return secrets.token_urlsafe(16)
    
    def _hash_password(self, password: str) -> str:
        """Hash a password using SHA-256 with salt"""
        salt = secrets.token_hex(16)
        return hashlib.sha256((password + salt).encode()).hexdigest() + ":" + salt
    
    def _verify_password(self, password: str, password_hash: str) -> bool:
        """Verify a password against its hash"""
        try:
            hash_part, salt = password_hash.split(":")
            return hashlib.sha256((password + salt).encode()).hexdigest() == hash_part
        except:
            return False
    
    def register_user(self, email: str, password: str, name: str, organization_id: str = None) -> Optional[str]:
        """Register a new user"""
        # Check if user already exists
        for user in self.users.values():
            if user.email.lower() == email.lower():
                return None
        
        # Check organization limits
        if organization_id:
            org = self.organizations.get(organization_id)
            if not org:
                return None
            
            # Count current users in org
            org_users = sum(1 for user in self.users.values() if user.organization_id == organization_id)
            limits = self.subscription_limits[org.subscription_tier]
            
            if limits['max_users'] != -1 and org_users >= limits['max_users']:
                logger.warning(f"Organization {organization_id} has reached user limit")
                return None
        
        # Create new user
        user_id = self._generate_id()
        user = User(
            id=user_id,
            email=email.lower(),
            password_hash=self._hash_password(password),
            name=name,
            organization_id=organization_id or list(self.organizations.keys())[0],
            role="member",
            subscription_tier="free",
            created_at=time.time()
        )
        
        self.users[user_id] = user
        self._save_data()
        
        logger.info(f"Registered new user: {email}")
        return user_id
    
    def authenticate_user(self, email: str, password: str) -> Optional[str]:
        """Authenticate a user and return session ID"""
        # Find user by email
        user = None
        for u in self.users.values():
            if u.email.lower() == email.lower():
                user = u
                break
        
        if not user or not user.is_active:
            return None
        
        # Verify password
        if not self._verify_password(password, user.password_hash):
            return None
        
        # Create session
        session_id = self._generate_id()
        session = Session(
            session_id=session_id,
            user_id=user.id,
            organization_id=user.organization_id,
            created_at=time.time(),
            expires_at=time.time() + (24 * 60 * 60)  # 24 hours
        )
        
        self.sessions[session_id] = session
        
        # Update last login
        user.last_login = time.time()
        self._save_data()
        
        logger.info(f"User {email} authenticated successfully")
        return session_id
    
    def validate_session(self, session_id: str) -> Optional[Session]:
        """Validate a session and return session data"""
        session = self.sessions.get(session_id)
        if not session:
            return None
        
        # Check if session is expired
        if time.time() > session.expires_at:
            del self.sessions[session_id]
            return None
        
        return session
    
    def get_user_by_session(self, session_id: str) -> Optional[User]:
        """Get user data from session ID"""
        session = self.validate_session(session_id)
        if not session:
            return None
        
        return self.users.get(session.user_id)
    
    def get_organization_by_session(self, session_id: str) -> Optional[Organization]:
        """Get organization data from session ID"""
        session = self.validate_session(session_id)
        if not session:
            return None
        
        return self.organizations.get(session.organization_id)
    
    def logout(self, session_id: str) -> bool:
        """Logout a user by invalidating their session"""
        if session_id in self.sessions:
            del self.sessions[session_id]
            logger.info(f"User logged out: {session_id}")
            return True
        return False
    
    def create_organization(self, name: str, domain: str = None, owner_id: str = None) -> Optional[str]:
        """Create a new organization"""
        org_id = self._generate_id()
        org = Organization(
            id=org_id,
            name=name,
            domain=domain,
            subscription_tier="free",
            max_users=self.subscription_limits['free']['max_users'],
            max_conversations=self.subscription_limits['free']['max_conversations'],
            max_summarizers=self.subscription_limits['free']['max_summarizers'],
            created_at=time.time(),
            owner_id=owner_id or ""
        )
        
        self.organizations[org_id] = org
        self._save_data()
        
        logger.info(f"Created organization: {name}")
        return org_id
    
    def check_usage_limits(self, organization_id: str, resource_type: str, current_count: int) -> bool:
        """Check if organization is within usage limits"""
        org = self.organizations.get(organization_id)
        if not org:
            return False
        
        limits = self.subscription_limits[org.subscription_tier]
        limit_key = f"max_{resource_type}"
        
        if limit_key not in limits:
            return True
        
        limit = limits[limit_key]
        if limit == -1:  # Unlimited
            return True
        
        return current_count < limit
    
    def get_usage_stats(self, organization_id: str) -> Dict:
        """Get usage statistics for an organization"""
        org = self.organizations.get(organization_id)
        if not org:
            return {}
        
        limits = self.subscription_limits[org.subscription_tier]
        
        # Count current usage
        user_count = sum(1 for user in self.users.values() if user.organization_id == organization_id)
        
        return {
            'organization_id': organization_id,
            'subscription_tier': org.subscription_tier,
            'users': {
                'current': user_count,
                'limit': limits['max_users'],
                'unlimited': limits['max_users'] == -1
            },
            'conversations': {
                'limit': limits['max_conversations'],
                'unlimited': limits['max_conversations'] == -1
            },
            'summarizers': {
                'limit': limits['max_summarizers'],
                'unlimited': limits['max_summarizers'] == -1
            },
            'api_calls': {
                'limit': limits['api_calls_per_day'],
                'unlimited': limits['api_calls_per_day'] == -1
            }
        }
    
    def upgrade_subscription(self, organization_id: str, new_tier: str) -> bool:
        """Upgrade organization subscription tier"""
        if new_tier not in self.subscription_limits:
            return False
        
        org = self.organizations.get(organization_id)
        if not org:
            return False
        
        old_tier = org.subscription_tier
        org.subscription_tier = new_tier
        
        # Update limits
        limits = self.subscription_limits[new_tier]
        org.max_users = limits['max_users']
        org.max_conversations = limits['max_conversations']
        org.max_summarizers = limits['max_summarizers']
        
        self._save_data()
        
        logger.info(f"Organization {organization_id} upgraded from {old_tier} to {new_tier}")
        return True


# Global auth system instance
auth_system = AuthSystem()
