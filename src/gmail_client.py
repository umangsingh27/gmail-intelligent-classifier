import os.path
import pickle
from typing import List, Optional
from googleapiclient.discovery import build
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from .config import settings
from .logger import logger

class GmailClient:
    def __init__(self):
        self.creds = None
        self.service = None
        self.scopes = settings.GMAIL_SCOPES

    def authenticate(self):
        """
        Handles OAuth2 authentication flow.
        """
        creds = None
        # The file token.json stores the user's access and refresh tokens.
        if os.path.exists(settings.GMAIL_TOKEN_FILE):
            try:
                with open(settings.GMAIL_TOKEN_FILE, 'rb') as token:
                    creds = pickle.load(token)
            except Exception as e:
                logger.warning(f"Failed to load token.json: {e}")
        
        # If there are no (valid) credentials available, let the user log in.
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                try:
                    creds.refresh(Request())
                except Exception as e:
                    logger.error(f"Error refreshing token: {e}")
                    creds = None
                    
            if not creds:
                if not os.path.exists(settings.GMAIL_CREDENTIALS_FILE):
                     raise FileNotFoundError(f"Credentials file '{settings.GMAIL_CREDENTIALS_FILE}' not found. Please place it in the project root.")
                
                flow = InstalledAppFlow.from_client_secrets_file(
                    settings.GMAIL_CREDENTIALS_FILE, self.scopes)
                creds = flow.run_local_server(port=0)
                
            # Save the credentials for the next run
            with open(settings.GMAIL_TOKEN_FILE, 'wb') as token:
                pickle.dump(creds, token)

        self.creds = creds
        self.service = build('gmail', 'v1', credentials=creds)
        logger.info("Gmail API service initialized successfully.")

    def fetch_unread_messages(self, limit: int = 10) -> List[dict]:
        """
        Fetches a batch of unread messages from Inbox.
        """
        if not self.service:
            logger.error("Gmail service not initialized - cannot fetch messages.")
            raise RuntimeError("Gmail client not authenticated.")

        logger.info(f"Checking for unread messages in INBOX (max batch size: {limit})...")
        try:
            results = self.service.users().messages().list(
                userId='me',
                labelIds=['INBOX'],
                q='is:unread',
                maxResults=limit
            ).execute()
            
            messages = results.get('messages', [])
            logger.info(f"API call successful. Found {len(messages)} unread message IDs.")
            
            full_messages = []
            for msg in messages:
                msg_id = msg['id']
                logger.debug(f"Fetching full content for message ID: {msg_id}")
                try:
                    # Fetch full payload
                    m = self.service.users().messages().get(
                        userId='me', id=msg_id, format='full'
                    ).execute()
                    full_messages.append(m)
                except Exception as e:
                    logger.error(f"Failed to fetch content for message {msg_id}: {e}")
            
            logger.info(f"Successfully retrieved content for {len(full_messages)}/{len(messages)} messages.")
            return full_messages
        except Exception as e:
            logger.error(f"Failed to list messages from Gmail API: {e}")
            return []

    def get_label_id(self, label_name: str) -> Optional[str]:
        """
        Finds the Label ID for a given Label Name.
        """
        logger.debug(f"Searching for label ID for: '{label_name}'")
        try:
            results = self.service.users().labels().list(userId='me').execute()
            labels = results.get('labels', [])
            for label in labels:
                if label['name'].lower() == label_name.lower():
                    logger.debug(f"Match found: Label '{label_name}' has ID '{label['id']}'")
                    return label['id']
            logger.debug(f"No match found for label: '{label_name}'")
        except Exception as e:
            logger.error(f"Error fetching labels from Gmail: {e}")
        return None

    def create_label(self, label_name: str) -> str:
        """
        Creates a new label and returns its ID.
        """
        logger.info(f"Attempting to create new Gmail label: '{label_name}'")
        try:
            label_object = {'name': label_name}
            created = self.service.users().labels().create(
                userId='me', body=label_object
            ).execute()
            logger.info(f"Successfully created label '{label_name}' with ID '{created['id']}'")
            return created['id']
        except Exception as e:
            logger.error(f"Failed to create label '{label_name}': {e}")
            raise

    def apply_label(self, msg_id: str, label_name: str, remove_inbox: bool = False):
        """
        Applies a label to a message. Auto-creates label if missing.
        Optionally archives message (removes INBOX label).
        """
        if settings.DRY_RUN:
            logger.info(f"[DRY RUN] Skipping label application for message {msg_id} -> '{label_name}'")
            return

        logger.info(f"Applying label '{label_name}' to message {msg_id}...")
        label_id = self.get_label_id(label_name)
        if not label_id:
            logger.info(f"Label '{label_name}' missing from Gmail account. Creating it now.")
            label_id = self.create_label(label_name)
        
        body = {
            'addLabelIds': [label_id],
            'removeLabelIds': ['INBOX'] if remove_inbox else []
        }
        
        try:
            self.service.users().messages().modify(
                userId='me', id=msg_id, body=body
            ).execute()
            status_msg = f"Successfully assigned '{label_name}' to {msg_id}"
            if remove_inbox:
                status_msg += " and archived from INBOX"
            logger.info(status_msg)
        except Exception as e:
            logger.error(f"Failed to modify Gmail message {msg_id}: {e}")
