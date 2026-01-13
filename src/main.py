import time
import signal
import sys
import os
from .config import settings
from .logger import logger
from .gmail_client import GmailClient
from .processor import EmailProcessor
from .llm_engine import LLMEngine
from .storage import Storage

class Application:
    def __init__(self):
        self.lock_file = "app.lock"
        if os.path.exists(self.lock_file):
            logger.critical("Another instance of the application is already running! (app.lock found)")
            sys.exit(1)
        
        with open(self.lock_file, "w") as f:
            f.write(str(os.getpid()))

        self.running = True
        self.gmail = GmailClient()
        self.processor = EmailProcessor()
        self.llm = LLMEngine()
        self.storage = Storage()
        
        # Signal handling
        signal.signal(signal.SIGINT, self.shutdown)
        signal.signal(signal.SIGTERM, self.shutdown)

    def shutdown(self, signum, frame):
        logger.info("Shutdown signal received. Exiting...")
        self.running = False
        if os.path.exists(self.lock_file):
            os.remove(self.lock_file)

    def run_once(self):
        logger.info("--- New Processing Cycle Started ---")
        try:
            # 1. Fetch
            messages = self.gmail.fetch_unread_messages(limit=settings.MAX_EMAILS_PER_BATCH)
            if not messages:
                logger.info("Cycle complete: No new unread messages in INBOX.")
                return

            logger.info(f"Retrieved {len(messages)} potential messages for processing.")
            for idx, msg_raw in enumerate(messages, 1):
                msg_id = msg_raw.get('id')
                logger.info(f"Processing Item {idx}/{len(messages)} (Message ID: {msg_id})")
                
                # 2. Idempotency Check
                if self.storage.is_processed(msg_id):
                    logger.info(f"Skipping: Message {msg_id} already exists in local database.")
                    continue

                # 3. Parse
                logger.debug(f"Parsing raw message structure for {msg_id}...")
                try:
                    email_data = self.processor.parse_gmail_message(msg_raw)
                    body_len = len(email_data.get('body', ''))
                    logger.info(f"Email Parsed. Subject: '{email_data.get('subject')}' | From: {email_data.get('sender')} | Body: {body_len} chars.")
                except Exception as e:
                    logger.error(f"Failed to parse email {msg_id}: {e}")
                    continue

                # 4. Classify
                logger.info(f"Sending to LLM for classification...")
                classification = self.llm.classify_email(email_data)
                
                if not classification:
                    logger.warning(f"Classification failed for {msg_id}. Skipping this item to retry later.")
                    continue

                category = classification.get('category')
                
                # 5. Label
                if category:
                    logger.info(f"Decision: Assigning category '{category}' to message {msg_id}")
                    try:
                        self.gmail.apply_label(msg_id, category, remove_inbox=True)
                        # 6. Mark Processed
                        logger.debug(f"Recording processing status in local DB for {msg_id}...")
                        self.storage.mark_processed(
                            msg_id, 
                            category, 
                            subject=email_data.get('subject', ''),
                            sender=email_data.get('sender', '')
                        )
                        logger.info(f"Successfully finalized Item {idx}.")
                    except Exception as e:
                        logger.error(f"Transaction failed for {msg_id}: {e}")
                else:
                    logger.warning(f"Inconclusive result: No category determined by LLM for {msg_id}. Skipping labeling.")

            logger.info("--- Processing Cycle Finished Successfully ---")

        except Exception as e:
            logger.error(f"Critical failure in processing cycle: {e}")

    def start(self):
        logger.info("Starting Gmail Classification Service...")
        
        try:
            self.gmail.authenticate()
        except Exception as e:
            logger.critical(f"Authentication failed: {e}")
            sys.exit(1)

        while self.running:
            start_time = time.time()
            self.run_once()
            
            # Smart sleep
            elapsed = time.time() - start_time
            sleep_time = max(0, settings.POLL_INTERVAL_SECONDS - elapsed)
            logger.info(f"Sleeping for {sleep_time:.1f} seconds...")
            time.sleep(sleep_time)

if __name__ == "__main__":
    app = Application()
    app.start()
