import unittest
from src.processor import EmailProcessor

class TestEmailProcessor(unittest.TestCase):
    def test_clean_body_html(self):
        html = """
        <html>
            <head><style>body { color: red; }</style></head>
            <body>
                <p>Hello World</p>
                <script>alert('bad');</script>
            </body>
        </html>
        """
        cleaned = EmailProcessor.clean_body(html)
        self.assertNotIn("color: red", cleaned)
        self.assertNotIn("alert", cleaned)
        self.assertIn("Hello World", cleaned)

    def test_clean_body_plain(self):
        text = "Just some plain text."
        cleaned = EmailProcessor.clean_body(text)
        self.assertEqual(cleaned.strip(), text)

    def test_parse_message(self):
        # Mock Gmail API Message Resource
        mock_msg = {
            "id": "123",
            "snippet": "Snippet...",
            "payload": {
                "headers": [
                    {"name": "Subject", "value": "Test Subject"},
                    {"name": "From", "value": "test@example.com"}
                ],
                "body": {"data": "SGVsbG8gV29ybGQ="} # "Hello World" in Base64
            }
        }
        
        parsed = EmailProcessor.parse_gmail_message(mock_msg)
        self.assertEqual(parsed['subject'], "Test Subject")
        self.assertEqual(parsed['sender'], "test@example.com")
        self.assertIn("Hello World", parsed['body'])

if __name__ == '__main__':
    unittest.main()
