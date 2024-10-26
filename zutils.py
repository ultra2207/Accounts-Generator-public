import imaplib
import email
import re
import time
import random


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
            time.sleep(10)
        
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
                    
                    # Check for <!-- Auth Code --> section first
                    auth_section_match = re.search(r'<!-- Auth Code -->(.*?)<!-- END Auth Code -->', body, re.DOTALL)
                    if auth_section_match:
                        auth_section = auth_section_match.group(1)
                        # Find all 5-character alphanumeric sequences
                        codes = re.findall(r'[A-Z0-9]{5}', auth_section)
                        if codes:
                            if len(codes) > 1:
                                print(f"Warning: Found multiple 5-character alphanumeric codes in auth section: {codes}")
                            return codes[0]

                    # Check for "Login Code" label with a 5-character alphanumeric code
                    login_code_matches = re.findall(r'Login Code\s+([A-Z0-9]{5})', body)
                    if login_code_matches:
                        if len(login_code_matches) > 1:
                            print(f"Warning: Found multiple 5-character alphanumeric codes after 'Login Code': {login_code_matches}")
                        return login_code_matches[0]
            
            time.sleep(10)
        
        # Fallback: check older emails
        older_emails = fetch_older_emails(conn)
        for msg in older_emails:
            body = get_email_body(msg)
            if body:
                with open('emails.txt', 'a', encoding='utf-8') as f:
                    f.write(f"{body}\n=================\n")
                
                auth_section_match = re.search(r'<!-- Auth Code -->(.*?)<!-- END Auth Code -->', body, re.DOTALL)
                if auth_section_match:
                    auth_section = auth_section_match.group(1)
                    codes = re.findall(r'[A-Z0-9]{5}', auth_section)
                    if codes:
                        if len(codes) > 1:
                            print(f"Warning: Found multiple 5-character alphanumeric codes in auth section: {codes}")
                        return codes[0]

                login_code_matches = re.findall(r'Login Code\s+([A-Z0-9]{5})', body)
                if login_code_matches:
                    if len(login_code_matches) > 1:
                        print(f"Warning: Found multiple 5-character alphanumeric codes after 'Login Code': {login_code_matches}")
                    return login_code_matches[0]
        
        return None
    finally:
        try:
            conn.close()
            conn.logout()
        except:
            pass



def generate_steam_password(username):
   # Step 1: Handle if username is less than 6 chars
   if len(username) < 6:
       username = username + 'x' * (6 - len(username))
   
   # Step 2: Take last 6 chars and put them at start 
   last_six = username[-6:]
   remaining = username[:-6] if len(username) > 6 else ""
   
   # Step 3: Filter remaining string to keep only alphanumeric
   filtered_remaining = ''.join(c for c in remaining if c.isalnum())
   
   # Step 4: Construct initial password
   password = last_six + '@' + filtered_remaining
   
   # Step 5: Handle length constraints
   # If less than 9, add random numbers before @
   if len(password) < 9:
       needed = 9 - len(password)
       random_nums = ''.join(str(random.randint(0,9)) for _ in range(needed))
       at_pos = password.find('@')
       password = password[:at_pos] + random_nums + password[at_pos:]
   
   # If more than 14, truncate while preserving @
   if len(password) > 14:
       at_pos = password.find('@')
       if at_pos > 13:  # If @ is beyond position 13
           password = password[:13] + '@'
       else:
           password = password[:at_pos] + '@' + password[at_pos+1:14]
   
   # Step 6: Check conditions and fix if needed
   has_number = any(c.isdigit() for c in password)
   has_upper = any(c.isupper() for c in password)
   has_lower = any(c.islower() for c in password)
   
   # Fix missing conditions
   if not has_number:
       password += '1'
   
   if not has_upper or not has_lower:
       if len(password) > 0:
           first_alpha_idx = next((i for i, c in enumerate(password) if c.isalpha()), 0)
           if first_alpha_idx < len(password):
               if not has_upper:
                   password = (password[:first_alpha_idx] + 
                             password[first_alpha_idx].upper() + 
                             password[first_alpha_idx + 1:])
               elif not has_lower:
                   password = (password[:first_alpha_idx] + 
                             password[first_alpha_idx].lower() + 
                             password[first_alpha_idx + 1:])
   
   return password


def create_username(firstpart):
   # Clean firstpart to keep only alphanumeric characters
   firstpart = ''.join(c for c in firstpart if c.isalnum())
   
   # Add 6 random digits
   random_digits = ''.join(str(random.randint(0,9)) for _ in range(6))
   result = firstpart + random_digits
   
   # If less than 10 chars, add more random digits
   while len(result) < 10:
       result += str(random.randint(0,9))
       
   # If more than 30 chars, truncate
   if len(result) > 30:
       result = result[:30]
       
   return result
