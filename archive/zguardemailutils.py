import base64
import poplib
import requests
import email
import re
import time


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
    

def build_steamguard_command(steamguard_proxy: str) -> str:
    """
    Constructs the steamGuard linker command with a proxy and optional credentials.

    Parameters:
    - steamguard_proxy: str - A string in the format "proxy_address;username;password".
      If username and password are not needed, use the format "proxy_address;;".

    Returns:
    - str: The full command to run `steamGuard linker` with proxy settings.
    """
    # Split the steamguard_proxy string
    parts = steamguard_proxy.split(';')
    proxy_address = parts[0]
    username = parts[1] if len(parts) > 1 and parts[1] else None
    password = parts[2] if len(parts) > 2 and parts[2] else None

    # Base command for steamGuard linker
    command = ["steamguard", "setup"]

    # Add the --http_proxy argument if a proxy address is provided
    if proxy_address:
        command.extend(["--http-proxy", proxy_address])

    # Add the --proxy_credentials argument if both username and password are provided
    if username and password:
        credentials = f"{username}:{password}"
        command.extend(["--proxy-credentials", credentials])

    # Join the command list into a single string for execution
    return " ".join(command)
