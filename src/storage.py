import sqlite3
import datetime
from .config import settings
from .logger import logger

class Storage:
    def __init__(self):
        self.db_path = settings.DB_PATH
        self._init_db()

    def _init_db(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS processed_emails (
                id TEXT PRIMARY KEY,
                timestamp DATETIME,
                category TEXT,
                subject TEXT,
                sender TEXT
            )
        ''')
        conn.commit()
        conn.close()
        logger.info(f"Storage initialized at {self.db_path}")

    def is_processed(self, msg_id: str) -> bool:
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('SELECT 1 FROM processed_emails WHERE id = ?', (msg_id,))
        result = cursor.fetchone()
        conn.close()
        return result is not None

    def mark_processed(self, msg_id: str, category: str, subject: str = "", sender: str = ""):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        try:
            cursor.execute(
                'INSERT INTO processed_emails (id, timestamp, category, subject, sender) VALUES (?, ?, ?, ?, ?)',
                (msg_id, datetime.datetime.now(), category, subject, sender)
            )
            conn.commit()
            logger.info(f"Marked email {msg_id} as processed with category {category}")
        except sqlite3.IntegrityError:
            logger.warning(f"Email {msg_id} already exists in DB")
        finally:
            conn.close()

    def get_all_processed(self):
        """Returns all processed emails with full details"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('SELECT id, timestamp, category, subject, sender FROM processed_emails ORDER BY timestamp DESC')
        results = cursor.fetchall()
        conn.close()
        return results
