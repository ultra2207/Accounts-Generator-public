import imaplib
import email
import re
import time

# Configuration for your email account
EMAIL = "sivasai2207@gmail.com"
PASSWORD = "vpgbndipkzluifsh"
IMAP_SERVER = "imap.gmail.com"
IMAP_PORT = 993

def connect_to_email():
    try:
        conn = imaplib.IMAP4_SSL(IMAP_SERVER, IMAP_PORT)
        conn.login(EMAIL, PASSWORD)
        return conn
    except imaplib.IMAP4.error as e:
        print(f"Login failed: {e}")
        return None

def get_email_body(msg):
    if msg is None:
        return None
        
    if msg.is_multipart():
        for part in msg.walk():
            if part.get_content_type() == "text/plain":
                payload = part.get_payload(decode=True)
                if payload is not None:
                    try:
                        return payload.decode()
                    except UnicodeDecodeError:
                        try:
                            return payload.decode('utf-8', 'ignore')
                        except:
                            return None
    else:
        payload = msg.get_payload(decode=True)
        if payload is not None:
            try:
                return payload.decode()
            except UnicodeDecodeError:
                try:
                    return payload.decode('utf-8', 'ignore')
                except:
                    return None
    return None


def fetch_latest_email(conn):
    try:
        conn.select("INBOX")
        result, data = conn.search(None, "ALL")
        if result != "OK":
            return None
        
        latest_email_id = data[0].split()[-1]
        result, msg_data = conn.fetch(latest_email_id, "(RFC822)")
        
        if result == "OK":
            raw_email = msg_data[0][1]
            return email.message_from_bytes(raw_email)
        return None
    except Exception as e:
        print(f"Error fetching latest email: {e}")
        return None
        

def fetch_older_emails(conn, skip_first=True, limit=40):
    try:
        conn.select("INBOX")
        result, data = conn.search(None, "ALL")
        if result != "OK":
            return []
        
        email_ids = data[0].split()
        if skip_first:
            email_ids = email_ids[-limit-1:-1]  # Skip the latest email
        else:
            email_ids = email_ids[-limit:]
            
        emails = []
        for email_id in reversed(email_ids):
            result, msg_data = conn.fetch(email_id, "(RFC822)")
            if result == "OK":
                raw_email = msg_data[0][1]
                emails.append(email.message_from_bytes(raw_email))
        return emails
    except Exception as e:
        print(f"Error fetching older emails: {e}")
        return []
    

def get_steam_verification_link():
    conn = connect_to_email()
    if not conn:
        return None
    
    try:
        # First try latest email 3 times
        for attempt in range(3):
            msg = fetch_latest_email(conn)
            if msg:
                body = get_email_body(msg)
                if body:
                    verification_link = re.search(r'https://store\.steampowered\.com/account/newaccountverification[^\s]+', body)
                    if verification_link:
                        return verification_link.group(0)
            #print(f"No verification link in latest email, attempt {attempt + 1}/3")
            time.sleep(1)
        
        # Fallback: check older emails
        #print("Checking older emails for verification link...")
        older_emails = fetch_older_emails(conn)
        for msg in older_emails:
            body = get_email_body(msg)
            if body:
                verification_link = re.search(r'https://store\.steampowered\.com/account/newaccountverification[^\s]+', body)
                if verification_link:
                    return verification_link.group(0)
        
        return None
    finally:
        try:
            conn.close()
            conn.logout()
        except:
            pass


def get_steam_authenticator_code():
    conn = connect_to_email()
    if not conn:
        return None
    
    try:
        # First try latest email 3 times
        for attempt in range(3):
            msg = fetch_latest_email(conn)
            if msg:
                body = get_email_body(msg)
                if body:
                    with open('emails.txt', 'a', encoding='utf-8') as f:
                        f.write(f"{body}\n=================\n")
                    
                    # First get the auth code section
                    auth_section_match = re.search(r'<!-- Auth Code -->(.*?)<!-- END Auth Code -->', body, re.DOTALL)
                    if auth_section_match:
                        auth_section = auth_section_match.group(1)
                        # Find all 5-letter capital sequences
                        codes = re.findall(r'[A-Z]{5}', auth_section)
                        if codes:
                            if len(codes) > 1:
                                print(f"Warning: Found multiple 5-letter codes: {codes}")
                            return codes[0]
                            
            #print(f"No authenticator code in latest email, attempt {attempt + 1}/3")
            time.sleep(5)
        
        # Fallback: check older emails
        #print("Checking older emails for authenticator code...")
        older_emails = fetch_older_emails(conn)
        for msg in older_emails:
            body = get_email_body(msg)
            if body:
                with open('emails.txt', 'a', encoding='utf-8') as f:
                    f.write(f"{body}\n=================\n")
                
                auth_section_match = re.search(r'<!-- Auth Code -->(.*?)<!-- END Auth Code -->', body, re.DOTALL)
                if auth_section_match:
                    auth_section = auth_section_match.group(1)
                    codes = re.findall(r'[A-Z]{5}', auth_section)
                    if codes:
                        if len(codes) > 1:
                            print(f"Warning: Found multiple 5-letter codes: {codes}")
                        return codes[0]
        
        return None
    finally:
        try:
            conn.close()
            conn.logout()
        except:
            pass



# Example usage:
if __name__ == "__main__":
    # To get verification link
    link = get_steam_verification_link()
    if link:
        print(f"Found verification link: {link}")
    else:
        print("No verification link found")

    # To get authenticator code
    code = get_steam_authenticator_code()
    if code:
        print(f"Found authenticator code: {code}")
    else:
        print("No authenticator code found")