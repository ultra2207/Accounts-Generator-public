import base64
import poplib
import requests
import email
import re
import time
import random


def get_steam_verification_link(email_address, refresh_token, client_id):
    try:
        # Get access token
        data = {
            'client_id': client_id,
            'grant_type': 'refresh_token',
            'refresh_token': refresh_token
        }
        ret = requests.post('https://login.live.com/oauth20_token.srf', data=data)
        access_token = ret.json()['access_token']
        
        # Connect to email
        server = connect_to_email(email_address, access_token)
        if not server:
            return None
        
        try:
            for attempt in range(3):
                msg = fetch_latest_email(server)
                if msg:
                    body = get_email_body(msg)
                    if body:
                        verification_link = re.search(r'https://store\.steampowered\.com/account/newaccountverification[^\s]+', body)
                        if verification_link:
                            return verification_link.group(0)
                time.sleep(10)
            
            older_emails = fetch_older_emails(server)
            for msg in older_emails:
                body = get_email_body(msg)
                if body:
                    verification_link = re.search(r'https://store\.steampowered\.com/account/newaccountverification[^\s]+', body)
                    if verification_link:
                        return verification_link.group(0)
            
            return None
        finally:
            server.quit()
    except Exception as e:
        print(f"Error in get_steam_verification_link: {e}")
        return None

def get_steam_authenticator_code(email_address, refresh_token, client_id):
    try:
        # Get access token
        data = {
            'client_id': client_id,
            'grant_type': 'refresh_token',
            'refresh_token': refresh_token
        }
        ret = requests.post('https://login.live.com/oauth20_token.srf', data=data)
        access_token = ret.json()['access_token']
        
        # Connect to email
        server = connect_to_email(email_address, access_token)
        if not server:
            return None
        
        try:
            for attempt in range(3):
                msg = fetch_latest_email(server)
                if msg:
                    body = get_email_body(msg)
                    if body:
                        with open('emails.txt', 'a', encoding='utf-8') as f:
                            f.write(f"{body}\n=================\n")
                        
                        auth_section_match = re.search(r'<!-- Auth Code -->(.*?)<!-- END Auth Code -->', body, re.DOTALL)
                        if auth_section_match:
                            auth_section = auth_section_match.group(1)
                            codes = re.findall(r'[A-Z0-9]{5}', auth_section)
                            if codes:
                                return codes[0]

                        login_code_matches = re.findall(r'Login Code\s+([A-Z0-9]{5})', body)
                        if login_code_matches:
                            return login_code_matches[0]
                
                time.sleep(10)
            
            older_emails = fetch_older_emails(server)
            for msg in older_emails:
                body = get_email_body(msg)
                if body:
                    auth_section_match = re.search(r'<!-- Auth Code -->(.*?)<!-- END Auth Code -->', body, re.DOTALL)
                    if auth_section_match:
                        auth_section = auth_section_match.group(1)
                        codes = re.findall(r'[A-Z0-9]{5}', auth_section)
                        if codes:
                            return codes[0]

                    login_code_matches = re.findall(r'Login Code\s+([A-Z0-9]{5})', body)
                    if login_code_matches:
                        return login_code_matches[0]
            
            return None
        finally:
            server.quit()
    except Exception as e:
        print(f"Error in get_steam_authenticator_code: {e}")
        return None

# Helper functions remain the same
def connect_to_email(email_address, access_token):
    try:
        server = poplib.POP3_SSL('outlook.office365.com', 995)
        auth_string = f"user={email_address}\1auth=Bearer {access_token}\1\1"
        encoded_auth_string = base64.b64encode(auth_string.encode("utf-8")).decode("utf-8")
        server._shortcmd('AUTH XOAUTH2')
        server._shortcmd(f'{encoded_auth_string}')
        return server
    except Exception as e:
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

def fetch_latest_email(server):
    try:
        num_messages = len(server.list()[1])
        if num_messages == 0:
            return None
            
        response, lines, octets = server.retr(num_messages)
        msg_content = b"\n".join(lines).decode("utf-8")
        return email.message_from_string(msg_content)
    except Exception as e:
        print(f"Error fetching latest email: {e}")
        return None

def fetch_older_emails(server, skip_first=True, limit=40):
    try:
        num_messages = len(server.list()[1])
        if num_messages == 0:
            return []
            
        start_index = num_messages - limit
        if start_index < 1:
            start_index = 1
            
        if skip_first:
            end_index = num_messages - 1
        else:
            end_index = num_messages
            
        emails = []
        for i in range(start_index, end_index + 1):
            response, lines, octets = server.retr(i)
            msg_content = b"\n".join(lines).decode("utf-8")
            emails.append(email.message_from_string(msg_content))
        return list(reversed(emails))
    except Exception as e:
        print(f"Error fetching older emails: {e}")
        return []
    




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
