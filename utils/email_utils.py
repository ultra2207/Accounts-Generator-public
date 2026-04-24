import imaplib
import email
from email.header import decode_header
import os
import sys
from pathlib import Path
ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))
from dotenv import load_dotenv
from utils.logger import get_custom_logger

logger = get_custom_logger()

load_dotenv(dotenv_path='.venv/.env')

EMAIL_ACCOUNT = os.getenv('EMAIL_ACCOUNT')
APP_PASSWORD = os.getenv('APP_PASSWORD')
IMAP_SERVER = "imap.mail.me.com"
IMAP_PORT = 993


def _decode_payload(part) -> str:
    payload = part.get_payload(decode=True)
    if isinstance(payload, bytes):
        return payload.decode('utf-8', errors='ignore')
    return ""

try:
    logger.info("Connecting to iCloud IMAP server...")
    mail = imaplib.IMAP4_SSL(IMAP_SERVER, IMAP_PORT)
    
    logger.info("Logging in...")
    if EMAIL_ACCOUNT is None or APP_PASSWORD is None:
        raise RuntimeError("EMAIL_ACCOUNT and APP_PASSWORD must be set")
    mail.login(EMAIL_ACCOUNT, APP_PASSWORD)
    logger.info("Login successful!")
    
    # Select inbox
    mail.select("INBOX")
    
    # Search for all emails
    status, messages = mail.search(None, "ALL")
    email_ids = messages[0].split()
    
    logger.info(f"Total emails found: {len(email_ids)}")
    
    if len(email_ids) > 0:
        # Get the last email ID
        latest_email_id = email_ids[-1]
        logger.info(f"Fetching email ID: {latest_email_id}")
        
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
                
                logger.info("\n" + "="*50)
                logger.info("LAST EMAIL DETAILS")
                logger.info("="*50)
                logger.info(f"From: {from_}")
                logger.info(f"Subject: {subject}")
                logger.info(f"Date: {date}")
                logger.info("="*50)
                
                # Extract body
                if msg.is_multipart():
                    for part in msg.walk():
                        if part.get_content_type() == "text/plain":
                            try:
                                body = _decode_payload(part)
                                logger.info("\nBody:")
                                logger.info(body[:500])
                                break
                            except Exception:
                                pass
                else:
                    try:
                        body = _decode_payload(msg)
                        logger.info("\nBody:")
                        logger.info(body[:500])
                    except Exception:
                        logger.info("\n(Could not decode body)")
    
    mail.logout()
    logger.info("\nDisconnected successfully")
    
except Exception as e:
    logger.error(f"Error: {e}")
