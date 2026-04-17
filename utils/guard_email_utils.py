import imaplib
import email
import re
import time
import sqlite3
import sys
sys.path.insert(0, r"C:\Users\Sivasai\Documents\GitHub\Accounts-Generator")
from utils.logger import get_custom_logger

logger = get_custom_logger()

DB_FILE = r"C:\Users\Sivasai\Documents\GitHub\Accounts-Generator\database\database.db"


def get_icloud_email_from_hidemyemail(hidemyemail_address) -> str | None:
    """
    Get the iCloud email address associated with a HideMyEmail address
    
    Args:
        hidemyemail_address: The Hide My Email address
    
    Returns:
        The iCloud email address, or None if not found
    """
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    query = '''
        SELECT icloud_mail
        FROM hidemyemail_mails
        WHERE hidemyemail_mail_id = ?
    '''
    
    cursor.execute(query, (hidemyemail_address,))
    result = cursor.fetchone()
    
    cursor.close()
    conn.close()
    
    if result:
        return result[0]
    else:
        return None


def get_icloud_credentials(icloud_mail) -> dict[str, str] | None:
    """
    Get iCloud credentials from database
    
    Args:
        icloud_mail: The iCloud email address
    
    Returns:
        Dictionary with mail_id and app_password, or None
    """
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


def get_2fa_code_steamguard(email_id, is_confirm_code=False) -> str | None:
    """
    Fetch Steam Guard 2FA code from iCloud mail using IMAP.
    
    Args:
        email_id: The HideMyEmail address used for Steam account
        is_confirm_code: If True, extract the 5-digit confirmation code for mobile authenticator.
                        If False (default), extract the 5-character login code.
    
    Returns:
        The 2FA code string, or None if not found
    """
    # Get iCloud email from hidemyemail address
    icloud_mail = get_icloud_email_from_hidemyemail(email_id)
    if not icloud_mail:
        logger.error(f"Failed to find iCloud email for HideMyEmail: {email_id}")
        return None
    
    logger.info(f"Found iCloud email: {icloud_mail} for HideMyEmail: {email_id}")
    
    # Get iCloud credentials
    credentials = get_icloud_credentials(icloud_mail)
    if not credentials:
        logger.error(f"Failed to get credentials for {icloud_mail}")
        return None
    
    email_account = credentials["email"]
    app_password = credentials["app_password"]
    
    # IMAP settings for iCloud
    IMAP_SERVER = "imap.mail.me.com"
    IMAP_PORT = 993
    
    # Maximum number of attempts
    max_attempts = 12  # 12 attempts * 5 seconds = 1 minute
    attempts = 0
    code = None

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
                # Check last 8 emails (most recent first)
                emails_to_check = min(8, total_emails)
                found_match = False
                
                for i in range(emails_to_check):
                    # Get emails from newest to oldest
                    email_id_imap = email_ids[-(i + 1)]
                    
                    try:
                        # Fetch email using BODY.PEEK to not mark as read
                        status, msg_data = mail.fetch(email_id_imap, "(BODY.PEEK[])")
                        
                        if status == "OK":
                            for response_part in msg_data:
                                if isinstance(response_part, tuple):
                                    msg = email.message_from_bytes(response_part[1])
                                
                                    # Check if email is for the correct hidemyemail address
                                    to_header = msg.get("To", "")
                                    if email_id.lower() not in to_header.lower():
                                        logger.trace(f"Email #{i+1}: Not for {email_id}")
                                        continue
                                    
                                    logger.trace(f"Email #{i+1}: For {email_id}, checking for 2FA code...")
                                    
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
                                    
                                    # Search for the appropriate code based on is_confirm_code
                                    if is_confirm_code:
                                        # Looking for 5-digit confirmation code for mobile authenticator
                                        # Pattern: "Please provide the following code to your mobile app to complete adding your authenticator:\nJMGVW"
                                        
                                        # Debug: Check if the key phrase exists
                                        if "add an authenticator" in body.lower() or "adding your authenticator" in body.lower():
                                            logger.info(f"  Email #{i+1}: Found authenticator email, extracting code...")
                                        
                                        # Try multiple patterns to catch the code
                                        # Pattern 1: Look for 5-char code in styled td tag (from HTML emails)
                                        # This matches the format: <td style="...">CODE</td>
                                        pattern1 = r'<td[^>]*style="font-size:48px[^>]*>[\s\r\n]*([A-Z0-9]{5})[\s\r\n]*</td>'
                                        match = re.search(pattern1, body, re.IGNORECASE)
                                        
                                        # Pattern 2: After "authenticator:" in plain text with various whitespace/newlines
                                        if not match:
                                            pattern2 = r'complete adding your authenticator:[\s\r\n]+([A-Z0-9]{5})[\s\r\n]'
                                            match = re.search(pattern2, body, re.IGNORECASE)
                                        
                                        # Pattern 3: Look for 5-char code between HTML tags (generic)
                                        # Only match if code is surrounded by closing/opening tags (not attributes)
                                        if not match:
                                            pattern3 = r'>[\s\r\n]+([A-Z0-9]{5})[\s\r\n]+<'
                                            matches = re.finditer(pattern3, body)
                                            for m in matches:
                                                potential_code = m.group(1)
                                                # Exclude common HTML-like patterns and attribute values
                                                if potential_code.lower() not in ['table', 'tbody', 'style', 'width', 'class', 'align', 'arial', 'color', 'solid', 'title']:
                                                    match = m
                                                    break
                                        
                                        # Validate the matched code is not an HTML tag or attribute
                                        if match:
                                            potential_code = match.group(1)
                                            # Additional validation: Exclude common HTML-like patterns
                                            excluded_words = ['table', 'tbody', 'style', 'width', 'class', 'align', 'arial', 
                                                            'color', 'solid', 'title', 'https', 'http:', 'xmlns', 'serif']
                                            if potential_code.lower() not in excluded_words and not potential_code.startswith('0'):
                                                code = potential_code
                                                logger.info(f"✓ Found mobile authenticator confirmation code: {code}")
                                                found_match = True
                                                break
                                            else:
                                                logger.trace(f"  Rejected HTML-like code: {potential_code}")
                                        else:
                                            logger.trace(f"  No confirmation code found in email #{i+1}")
                                    else:
                                        # Looking for 5-character Steam Guard login code
                                        # Pattern: "It looks like you are trying to log in from a new device. Here is the Steam Guard code you need to access your account:\n...\nXGM94"
                                        # The code appears after "Request made from" and country line, as the last line before whitespace
                                        
                                        # Try to find the code after "Request made from"
                                        pattern = r'Request made from\s+[\w\s]+\s+([A-Z0-9]{5})\s*$'
                                        match = re.search(pattern, body, re.MULTILINE | re.IGNORECASE)
                                        
                                        if not match:
                                            # Fallback: Look for standalone 5-char uppercase alphanumeric code on its own line
                                            # after "Here is the Steam Guard code"
                                            pattern = r'Here is the Steam Guard code you need to access your account:.*?^([A-Z0-9]{5})\s*$'
                                            match = re.search(pattern, body, re.MULTILINE | re.DOTALL | re.IGNORECASE)
                                        
                                        if match:
                                            code = match.group(1)
                                            logger.info(f"✓ Found Steam Guard login code: {code}")
                                            found_match = True
                                            break
                                        else:
                                            logger.trace(f"  No login code found in email #{i+1}")
                                    
                                    if found_match:
                                        break
                    
                    except Exception as e:
                        logger.trace(f"Error processing email #{i+1}: {e}")
                        continue
                    
                    if found_match:
                        break
                
                # If we checked all emails but didn't find the code, log it
                if not found_match:
                    logger.trace(f"Checked {emails_to_check} emails but didn't find matching code")
            else:
                logger.trace("No emails found in inbox")
            
            if code is None:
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
        return None
    
    if attempts == max_attempts:
        logger.error("❌ Max attempts reached, unable to retrieve 2FA code")
        return None
    
    return code

