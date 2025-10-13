import imaplib
import email
from email.header import decode_header
import os
from dotenv import load_dotenv

load_dotenv(dotenv_path='.venv/.env')

EMAIL_ACCOUNT = os.getenv('EMAIL_ACCOUNT')
APP_PASSWORD = os.getenv('APP_PASSWORD')
IMAP_SERVER = "imap.mail.me.com"
IMAP_PORT = 993

try:
    print("Connecting to iCloud IMAP server...")
    mail = imaplib.IMAP4_SSL(IMAP_SERVER, IMAP_PORT)
    
    print("Logging in...")
    mail.login(EMAIL_ACCOUNT, APP_PASSWORD)
    print("Login successful!")
    
    # Select inbox
    mail.select("INBOX")
    
    # Search for all emails
    status, messages = mail.search(None, "ALL")
    email_ids = messages[0].split()
    
    print(f"Total emails found: {len(email_ids)}")
    
    if len(email_ids) > 0:
        # Get the last email ID
        latest_email_id = email_ids[-1]
        print(f"Fetching email ID: {latest_email_id}")
        
        # Use BODY.PEEK instead of RFC822 for iCloud
        status, msg_data = mail.fetch(latest_email_id, "(BODY.PEEK[])")
        
        for response_part in msg_data:
            if isinstance(response_part, tuple):
                msg = email.message_from_bytes(response_part[1])
                
                # Decode subject
                subject_header = msg.get("Subject", "No Subject")
                if subject_header:
                    subject_parts = decode_header(subject_header)
                    subject = ""
                    for content, encoding in subject_parts:
                        if isinstance(content, bytes):
                            subject += content.decode(encoding or 'utf-8', errors='ignore')
                        else:
                            subject += str(content)
                else:
                    subject = "No Subject"
                
                from_ = msg.get("From")
                date = msg.get("Date")
                
                print("\n" + "="*50)
                print("LAST EMAIL DETAILS")
                print("="*50)
                print(f"From: {from_}")
                print(f"Subject: {subject}")
                print(f"Date: {date}")
                print("="*50)
                
                # Extract body
                if msg.is_multipart():
                    for part in msg.walk():
                        if part.get_content_type() == "text/plain":
                            try:
                                body = part.get_payload(decode=True).decode('utf-8', errors='ignore')
                                print("\nBody:")
                                print(body[:500])
                                break
                            except Exception:
                                pass
                else:
                    try:
                        body = msg.get_payload(decode=True).decode('utf-8', errors='ignore')
                        print("\nBody:")
                        print(body[:500])
                    except Exception:
                        print("\n(Could not decode body)")
    
    mail.logout()
    print("\nDisconnected successfully")
    
except Exception as e:
    print(f"Error: {e}")
