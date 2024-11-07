from zutils import load_config, get_headers_email
import imaplib
import poplib
import re
import time
from urllib.parse import urlparse, parse_qs
from bs4 import BeautifulSoup
import requests
import base64


def imap_verify_email_url(email, password, session, g_creationSessionID, useragent): # not supported on beemail (do not use)
    config_data = load_config('config.json')
    email_url = config_data['email_url']
    use_ssl = config_data['ssl']
    # Maximum number of attempts
    max_attempts = 6
    attempts = 0
    imap_server = email_url
    username = email
    password = password
    # Choose the port to use: 143 for standard IMAP, 993 for secure IMAP
    # True for SSL (993), False for non-SSL (143)
    imap_port = 993 if use_ssl else 143
    href = ''
    # SSL connection or regular connection
    time.sleep(2)
    if use_ssl:
        mail = imaplib.IMAP4_SSL(imap_server, imap_port)
    else:
        mail = imaplib.IMAP4(imap_server, imap_port)
    mail.login(username, password)
    urls = []
    while attempts < max_attempts:
        # Select the inbox
        mail.select("INBOX")
        # Search for emails
        status, messages = mail.search(None, "ALL")
        if status == "OK":
            for message_id in messages[0].split():
                # Get the plain text body of the email
                status, data = mail.fetch(message_id, "(BODY[TEXT])")
                if status == "OK":
                    raw_email = data[0][1]
                    text_body = raw_email.decode("utf-8")
                    # Search for links
                    url_pattern = r'https://store.steampowered.com/account/newaccountverification\?stoken=3D[^\r\n]*\r\n[^\r\n]*\r\n[^\r\n]*\r\n\r\n\r\n'
                    found_urls = re.findall(url_pattern, text_body)
                    for url in found_urls:
                        # Clean up URL
                        cleaned_url = url.replace("=3D", "=").replace("=\r\n", "").replace("\r\n", "")
                        urls.append(cleaned_url)
        junk_folder_names = ['Junk', 'Trash', 'Spam', 'Junk Email']
        junk_name = ''
        for folder_name in junk_folder_names:
            try:
                status, messages = mail.select(folder_name)
                if status == "OK":
                    junk_name = folder_name
                    break
            except imaplib.IMAP4.error as e:
                continue
        if junk_name != '':
            mail.select(junk_name)  # Junk folder names may vary, like "Trash" or "Junk Email"
            status, messages = mail.search(None, "ALL")
            if status == "OK":
                for message_id in messages[0].split():
                    # Get the plain text body of the email
                    status, data = mail.fetch(message_id, "(BODY[TEXT])")
                    if status == "OK":
                        raw_email = data[0][1]
                        text_body = raw_email.decode("utf-8")
                        url_pattern = r'https://store.steampowered.com/account/newaccountverification\?stoken=3D[^\r\n]*\r\n[^\r\n]*\r\n[^\r\n]*\r\n\r\n\r\n'
                        found_urls = re.findall(url_pattern, text_body)
                        for url in found_urls:
                            # Clean up URL
                            cleaned_url = url.replace("=3D", "=").replace("=\r\n", "").replace("\r\n", "")
                            urls.append(cleaned_url)
        for url in urls:
            # Parse URL
            parsed_url = urlparse(url)
            # Extract query string
            query_string = parsed_url.query
            # Parse query string into a dictionary
            params = parse_qs(query_string)
            creationid = params.get('creationid')
            if creationid[0] == g_creationSessionID:
                href = url
                break
        if href == "":
            print("No matching email or link found, retrying")
            attempts += 1
            time.sleep(5)
        else:
            break
    mail.logout()
    if attempts == max_attempts:
        print("Max attempts reached, unable to retrieve email or link")
    headers = get_headers_email(useragent)
    if href != '':
        res = session.get(href, headers=headers)
        soup = BeautifulSoup(res.content, "html.parser")
        target_tag = soup.find("div", class_="newaccount_email_verified_text error")
        if target_tag:
            print('Verification failed')
            return False
        else:
            print("Verification complete")
            return True
    else:
        print('Failed to retrieve verification link')
        return False


def pop_verify_email_url(email_address, refresh_token, client_id, session, g_creationSessionID, useragent):
    # Maximum number of attempts
    max_attempts = 6
    attempts = 0
    href = ''
    urls = []

    while attempts < max_attempts:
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
                print("Failed to connect to email server")
                attempts += 1
                time.sleep(5)
                continue

            # Get list of emails
            num_messages = len(server.list()[1])

            for i in range(num_messages):
                # Get email content
                raw_email = b'\n'.join(server.retr(i + 1)[1])
                text_body = raw_email.decode("utf-8")

                # Search for links
                url_pattern = r'https://store.steampowered.com/account/newaccountverification\?stoken=3D[^\n]*\n[^\n]*\n[^\n]*\n\n\n'
                found_urls = re.findall(url_pattern, text_body)
                for url in found_urls:
                    # Clean up URL
                    cleaned_url = url.replace("=3D", "=").replace("=\n", "").replace("\n", "")
                    urls.append(cleaned_url)

            # Check for correct URL
            for url in urls:
                # Parse URL
                parsed_url = urlparse(url)
                # Extract query string
                query_string = parsed_url.query
                # Parse query string into a dictionary
                params = parse_qs(query_string)
                creationid = params.get('creationid')
                if creationid and creationid[0] == g_creationSessionID:
                    href = url
                    break

            if href == "":
                print("No matching email or link found, retrying")
                attempts += 1
                time.sleep(5)
            else:
                break

            server.quit()

        except Exception as e:
            print(f"Error occurred: {e}")
            attempts += 1
            time.sleep(5)

    if attempts == max_attempts:
        print("Max attempts reached, unable to retrieve email or link")
        return False

    headers = get_headers_email(useragent)

    if href != '':
        res = session.get(href, headers=headers)
        soup = BeautifulSoup(res.content, "html.parser")
        target_tag = soup.find("div", class_="newaccount_email_verified_text error")
        if target_tag:
            print('Verification failed')
            return False
        else:
            print("Verification complete")
            return True
    else:
        print('Failed to retrieve verification link')
        return False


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