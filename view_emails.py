#!/usr/bin/env python3
"""
View all processed emails from the database in a readable format.
"""
import sys
import os

# Add project root to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from src.storage import Storage

def main():
    storage = Storage()
    emails = storage.get_all_processed()
    
    if not emails:
        print("No processed emails found in database.")
        return
    
    print(f"\n{'='*120}")
    print(f"{'PROCESSED EMAILS REPORT':<120}")
    print(f"{'='*120}\n")
    print(f"{'Timestamp':<20} | {'Category':<30} | {'Subject':<40} | {'Sender':<25}")
    print(f"{'-'*120}")
    
    for email in emails:
        msg_id, timestamp, category, subject, sender = email
        # Handle None values
        subject = subject or "[No Subject]"
        sender = sender or "[Unknown]"
        category = category or "[Uncategorized]"
        
        # Truncate long fields
        subject_short = (subject[:37] + '...') if len(subject) > 40 else subject
        sender_short = (sender[:22] + '...') if len(sender) > 25 else sender
        category_short = (category[:27] + '...') if len(category) > 30 else category
        
        print(f"{timestamp:<20} | {category_short:<30} | {subject_short:<40} | {sender_short:<25}")
    
    print(f"\n{'='*120}")
    print(f"Total: {len(emails)} emails processed\n")

if __name__ == "__main__":
    main()
