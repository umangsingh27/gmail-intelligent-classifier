import os
from enum import Enum
from typing import List, Optional
from pydantic_settings import BaseSettings

class EmailCategory(str, Enum):
    PERSONAL = "Personal Messages"
    WORK = "Professional / Work Emails"
    NETWORKING = "Networking"
    EDUCATIONAL = "Educational"
    ORDER_CONFIRMATIONS = "Order Confirmations"
    SHIPPING_UPDATES = "Shipping Updates"
    SECURITY_ALERTS = "Account Security Alerts"
    LEGAL_NOTICES = "Legal / Administrative Notices"
    PROMOTIONS = "Promotions & Sales"
    NEWSLETTERS = "Newsletters"
    PRODUCT_ANNOUNCEMENTS = "Product Announcements"
    ABANDONED_CART = "Abandoned Cart Reminders"
    WELCOME_SERIES = "Welcome Series"
    MILESTONES = "Milestone / Celebration Emails"
    RE_ENGAGEMENT = "Re-engagement Emails"
    SURVEYS = "Surveys & Feedback"
    LOYALTY = "Loyalty & Rewards"
    SOCIAL_ALERTS = "Social Media Alerts"
    SYSTEM_NOTIFICATIONS = "System Notifications"
    COMMUNITY_UPDATES = "Forum / Community Updates"
    SPAM = "Spam"
    PHISHING = "Phishing"
    SCAMS = "Scams"

class Settings(BaseSettings):
    # Gmail API
    GMAIL_CREDENTIALS_FILE: str = "credentials.json"
    GMAIL_TOKEN_FILE: str = "token.json"
    GMAIL_SCOPES: List[str] = ["https://www.googleapis.com/auth/gmail.modify"]
    
    # LLM Configuration
    LLM_API_KEY: str = os.getenv("LLM_API_KEY", "")
    LLM_MODEL_NAME: str = "openai/gpt-4o-mini" # Reliable OpenRouter model
    LLM_BASE_URL: str = "https://openrouter.ai/api/v1"
    
    # System Operational Config
    POLL_INTERVAL_SECONDS: int = 60
    MAX_EMAILS_PER_BATCH: int = 10
    DRY_RUN: bool = False # If True, will NOT apply labels
    
    # Storage
    DB_PATH: str = "processed_emails.db"

    class Config:
        env_file = ".env"

settings = Settings()
