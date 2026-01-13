import base64
from bs4 import BeautifulSoup
from tenacity import retry, stop_after_attempt
from typing import Dict, Any, Optional
from .logger import logger

class EmailProcessor:
    @staticmethod
    def get_header(headers: list, name: str) -> str:
        for h in headers:
            if h['name'].lower() == name.lower():
                return h['value']
        return ""

    @staticmethod
    def clean_body(html_content: str) -> str:
        """
        Extracts plain text from HTML, removing scripts/styles.
        """
        if not html_content:
            return ""
        soup = BeautifulSoup(html_content, 'html.parser')
        
        # Remove script and style elements
        for script in soup(["script", "style"]):
            script.extract()
            
        text = soup.get_text(separator=' ')
        
        # Collapse whitespace
        lines = (line.strip() for line in text.splitlines())
        chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
        text = '\n'.join(chunk for chunk in chunks if chunk)
        
        return text

    @staticmethod
    def parse_gmail_message(message: Dict[str, Any]) -> Dict[str, Any]:
        """
        Parses a raw Gmail API message resource into a clean dictionary.
        """
        payload = message.get('payload', {})
        headers = payload.get('headers', [])
        
        subject = EmailProcessor.get_header(headers, "Subject")
        sender = EmailProcessor.get_header(headers, "From")
        
        # Decode body
        body_data = ""
        if 'parts' in payload:
            for part in payload['parts']:
                if part['mimeType'] == 'text/plain':
                    data = part['body'].get('data')
                    if data:
                        body_data = base64.urlsafe_b64decode(data).decode('utf-8')
                        break # Prefer plain text if available
                elif part['mimeType'] == 'text/html':
                    data = part['body'].get('data')
                    if data:
                        # Fallback/Primary for HTML only emails
                        decoded = base64.urlsafe_b64decode(data).decode('utf-8')
                        body_data = EmailProcessor.clean_body(decoded)
        else:
            # Simple message (no parts)
            data = payload.get('body', {}).get('data')
            if data:
                decoded = base64.urlsafe_b64decode(data).decode('utf-8')
                if payload.get('mimeType') == 'text/html':
                     body_data = EmailProcessor.clean_body(decoded)
                else:
                    body_data = decoded

        # Truncate if too long (simple heuristic for now)
        # Assuming avg 4 chars per token, keep around 4000 tokens ~ 16000 chars
        truncated_body = body_data[:16000] if body_data else ""

        return {
            "id": message['id'],
            "subject": subject,
            "sender": sender,
            "body": truncated_body,
            "snippet": message.get('snippet', '')
        }
