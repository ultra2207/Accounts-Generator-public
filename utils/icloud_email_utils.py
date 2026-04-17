import imaplib
import email
import re
import time
import sys
sys.path.insert(0, r"C:\Users\Sivasai\Documents\GitHub\Accounts-Generator")
from urllib.parse import urlparse, parse_qs
from bs4 import BeautifulSoup
from utils.logger import get_custom_logger

logger = get_custom_logger()


def get_icloud_credentials(icloud_mail):
    """
    Get iCloud credentials from database
    
    Args:
        icloud_mail: The iCloud email address
    
    Returns:
        Dictionary with mail_id and app_password, or None
    """
    import sqlite3
    DB_FILE = r"C:\Users\Sivasai\Documents\GitHub\Accounts-Generator\database\database.db"
    
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    query = '''
        SELECT mail_id, app_password
        FROM icloud_mails
        WHERE mail_id = ?
    '''
    
    cursor.execute(query, (icloud_mail,))
    result = cursor.fetchone()
    
    cursor.close()
    conn.close()
    
    if result:
        return {
            "email": result[0],
            "app_password": result[1]
        }
    else:
        return None


def icloud_verify_email_url(icloud_mail, hidemyemail_address, session, g_creationSessionID, useragent):
    """
    Fetch Steam verification URL from iCloud mail using IMAP.
    
    Args:
        icloud_mail: The iCloud email address (used to access IMAP)
        hidemyemail_address: The Hide My Email address used for Steam registration
        session: Requests session for HTTP requests
        g_creationSessionID: Steam creation session ID
        useragent: User agent string
    
    Returns:
        True if verification successful, False otherwise
    """
    # Get iCloud credentials
    credentials = get_icloud_credentials(icloud_mail)
    if not credentials:
        logger.error(f"Failed to get credentials for {icloud_mail}")
        return False
    
    email_account = credentials["email"]
    app_password = credentials["app_password"]
    
    # IMAP settings for iCloud
    IMAP_SERVER = "imap.mail.me.com"
    IMAP_PORT = 993
    
    # Maximum number of attempts
    max_attempts = 12  # 12 attempts * 5 seconds = 1 minute
    attempts = 0
    href = ''

    def decode_payload(part) -> str:
        payload = part.get_payload(decode=True)
        if isinstance(payload, bytes):
            return payload.decode('utf-8', errors='ignore')
        return ""
    
    try:
        # Connect to iCloud IMAP with SSL
        logger.info(f"Connecting to iCloud IMAP for {email_account}...")
        mail = imaplib.IMAP4_SSL(IMAP_SERVER, IMAP_PORT)
        mail.login(email_account, app_password)
        logger.info("Successfully logged into iCloud IMAP")
        
        # Wait 8 seconds before first fetch
        logger.info("Waiting 8 seconds before first fetch...")
        time.sleep(8)

        while attempts < max_attempts:
            # Select INBOX
            mail.select("INBOX")
            
            # Get all email IDs
            status, messages = mail.search(None, "ALL")
            
            if status == "OK" and messages[0]:
                email_ids = messages[0].split()
                total_emails = len(email_ids)
                logger.info(f"Total emails in inbox: {total_emails}")
                
                # Check last 20 emails (most recent first)
                emails_to_check = min(20, total_emails)
                
                for i in range(emails_to_check):
                    # Get emails from newest to oldest
                    email_id = email_ids[-(i + 1)]
                    
                    try:
                        # Fetch email using BODY.PEEK to not mark as read
                        status, msg_data = mail.fetch(email_id, "(BODY.PEEK[])")
                        
                        if status == "OK":
                            for response_part in msg_data:
                                if isinstance(response_part, tuple):
                                    msg = email.message_from_bytes(response_part[1])
                                
                                    
                                    # Check if email is for the correct hidemyemail address
                                    to_header = msg.get("To", "")
                                    if hidemyemail_address.lower() not in to_header.lower():
                                        logger.trace(f"Email #{i+1}: From Steam but not for {hidemyemail_address}")
                                        continue
                                    
                                    logger.trace(f"Email #{i+1}: From Steam to {hidemyemail_address}, checking for verification URL...")
                                    
                                    # Extract email body
                                    body = ""
                                    if msg.is_multipart():
                                        for part in msg.walk():
                                            content_type = part.get_content_type()
                                            if content_type == "text/plain" or content_type == "text/html":
                                                try:
                                                    body += decode_payload(part)
                                                except Exception:
                                                    pass
                                    else:
                                        try:
                                            body = decode_payload(msg)
                                        except Exception:
                                            pass
                                    
                                    # Debug: Print a snippet of the body to see the URL format
                                    if "newaccountverification" in body:
                                        logger.trace("  Found 'newaccountverification' in email body")
                                        # Find the URL context (200 chars around it)
                                        idx = body.find("newaccountverification")
                                        snippet = body[max(0, idx-100):idx+200]
                                        logger.trace(f"  URL snippet: {snippet[:300]}")
                                    
                                    # Search for Steam verification link
                                    # Pattern to match: https://store.steampowered.com/account/newaccountverification?stoken=...&creationid=...
                                    # The stoken is a 64-char hex string, creationid is numeric
                                    url_pattern = r'https://store\.steampowered\.com/account/newaccountverification\?stoken=[a-f0-9]+&creationid=\d+'
                                    found_urls = re.findall(url_pattern, body)
                                    
                                    # If not found with strict pattern, try more permissive
                                    if not found_urls:
                                        logger.trace("  Strict pattern failed, trying permissive pattern...")
                                        # Match the URL base and capture everything until whitespace or HTML tag
                                        url_pattern = r'https://store\.steampowered\.com/account/newaccountverification[?&=a-zA-Z0-9]+'
                                        found_urls = re.findall(url_pattern, body)
                                        logger.trace(f"  Permissive pattern found {len(found_urls)} URLs")
                                    
                                    for url in found_urls:
                                        # Clean up URL - handle quoted-printable encoding
                                        cleaned_url = url.replace("=3D", "=").replace("=\r\n", "").replace("=\n", "").replace("\r\n", "").replace("\n", "")
                                        cleaned_url = cleaned_url.rstrip('.')
                                        
                                        logger.info(f"  Found verification URL: {cleaned_url[:80]}...")
                                        
                                        # Check if this URL has the matching creationSessionID
                                        try:
                                            parsed_url = urlparse(cleaned_url)
                                            params = parse_qs(parsed_url.query)
                                            creationid = params.get('creationid')
                                            
                                            if creationid and creationid[0] == g_creationSessionID:
                                                logger.info(f"✓ Found matching verification URL for session {g_creationSessionID}")
                                                href = cleaned_url
                                                break
                                            else:
                                                session_id = creationid[0] if creationid else 'None'
                                                logger.trace(f"  URL session ID ({session_id}) doesn't match ({g_creationSessionID})")
                                        except Exception as e:
                                            logger.trace(f"  Error parsing URL: {e}")
                                    
                                    if href:
                                        break
                    
                    except Exception as e:
                        logger.trace(f"Error processing email #{i+1}: {e}")
                        continue
                    
                    if href:
                        break
            else:
                logger.trace("No emails found in inbox")
            
            if href == "":
                logger.info(f"No matching email found (attempt {attempts + 1}/{max_attempts}), retrying in 5 seconds...")
                attempts += 1
                time.sleep(5)
            else:
                break
        
        # Close IMAP connection
        mail.logout()
        logger.info("Logged out from iCloud IMAP")
        
    except Exception as e:
        logger.error(f"Error connecting to iCloud IMAP: {e}")
        return False
    
    if attempts == max_attempts:
        logger.error("❌ Max attempts reached, unable to retrieve verification email")
        return False
    
    # Visit the verification URL
    if href != '':
        try:
            from utils.utils import get_headers_ap
            headers = get_headers_ap(useragent, "")
            
            logger.info("Visiting verification URL...")
            res = session.get(href, headers=headers)
            
            soup = BeautifulSoup(res.content, "html.parser")
            
            # Check for error message
            target_tag = soup.find("div", class_="newaccount_email_verified_text error")
            
            if target_tag:
                logger.error('❌ Email verification failed - error message found')
                return False
            else:
                logger.success("✓ Email verification complete!")
                return True
        
        except Exception as e:
            logger.error(f"Error visiting verification URL: {e}")
            return False
    else:
        logger.error('❌ Failed to retrieve verification link')
        return False
