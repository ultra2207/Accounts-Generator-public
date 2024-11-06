import json
import random
import re
import string
import requests
from faker import Faker


def get_new_session_and_proxy(session_time=20):
    # Define the base format for the proxy URL
    proxy_ip_base = (
        "socks5://ultra2207_pool-sageresolve_country-US_session-{session_id}"
        "_sesstime-{session_time}:Riya1588789@proxy.suborbit.al:1337"
    )

    # Generate a random session ID (16-character hex string)
    session_id = ''.join(random.choices(string.hexdigits[:16], k=16))

    # Format the proxy URL with the new session ID and session time
    proxy_url = proxy_ip_base.format(session_id=session_id, session_time=session_time)
    
    proxies = {
        "http": proxy_url,
        "https": proxy_url
    }

    session = requests.Session()
    session.proxies = proxies

    return session, proxy_url
    
def load_config(filename='config.json'):
    with open(filename, 'r') as f:
        config = json.load(f)
    return config


def get_headers(user_agent, cookie_str=None):
    headers = {
        "priority": "u=0, i",
        "^sec-ch-ua": "^\\^Microsoft",
        "sec-ch-ua-mobile": "?0",
        "^sec-ch-ua-platform": "^\\^Windows^^^",
        "sec-fetch-dest": "iframe",
        "sec-fetch-mode": "navigate",
        "sec-fetch-site": "cross-site",
        "upgrade-insecure-requests": "1",
        "Referer": "https://newassets.hcaptcha.com/",
        "User-Agent": user_agent,
        "Accept": "text/javascript, text/html, application/xml, text/xml, */*",
        "Connection": "keep-alive",
        "Sec-Fetch-Dest": "style",
        "Sec-Fetch-Mode": "no-cors",
        "Sec-Fetch-Site": "cross-site",
        "Origin": "https://store.steampowered.com",
        "content-type": "application/x-www-form-urlencoded; charset=UTF-8",
        "referer": "https://store.steampowered.com/",
        "x-prototype-version": "1.7",
        "x-requested-with": "XMLHttpRequest"
    }
    
    # Add cookie if provided
    if cookie_str:
        headers["^cookie"] = cookie_str

    return headers


def get_headers_ap(useragent, cookie_str):
    headers = {
        "Accept": "*/*",
        'Accept-Language': 'en-US,en;q=0.8',
        "Connection": "keep-alive",
        "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
        "^Cookie": cookie_str,
        "Origin": "https://store.steampowered.com",
        "Referer": "https://store.steampowered.com/join/?&snr=1_60_4__62",
        "Sec-Fetch-Dest": "empty",
        "Sec-Fetch-Mode": "cors",
        "Sec-Fetch-Site": "same-origin",
        "User-Agent": useragent,
        "X-Requested-With": "XMLHttpRequest",
        "^sec-ch-ua": "^\\^Microsoft",
        "sec-ch-ua-mobile": "?0",
        "^sec-ch-ua-platform": "^\\^Windows^^^"
    }
    return headers

def get_headers_email(useragent):
    headers = {
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8,en-GB;q=0.7,en-US;q=0.6",
        "Cache-Control": "max-age=0",
        "Connection": "keep-alive",
        "Sec-Fetch-Dest": "document",
        "Sec-Fetch-Mode": "navigate",
        "Sec-Fetch-Site": "none",
        "Sec-Fetch-User": "?1",
        "Upgrade-Insecure-Requests": "1",
        "User-Agent": useragent,
        "^sec-ch-ua": "^\\^Microsoft",
        "sec-ch-ua-mobile": "?0",
        "^sec-ch-ua-platform": "^\\^Windows^^^",
        "Referer": "",
        "^If-None-Match": "^\\^q1xZB/G+1WQWAESmLBacgbEbWJA=^^^",
        "If-Modified-Since": "Mon, 01 Apr 2024 15:21:46 GMT"
    }


def generate_random_account_name():
    fake = Faker()
    # Generate a base username
    base_name = fake.user_name()
    
    # Set the total desired length to a random value between 10 and 12
    total_length = random.randint(10, 12)
    
    # Calculate the number of digits needed to reach the desired total length
    num_digits = total_length - len(base_name)
    
    # If the base name is already too long, truncate it to fit within the limit
    if num_digits <= 0:
        return base_name[:total_length]
    
    # Generate a random number of the specified digit length
    random_number = ''.join(random.choices('0123456789', k=num_digits))
    
    # Return the username with the random number appended
    return f"{base_name}{random_number}"

def generate_random_password(length):
    characters = string.ascii_letters + string.digits
    return ''.join(random.choice(characters) for _ in range(length))


def check_account_name_availability(account_name, creation_session_id, ap_headers, session):
    base_url = 'https://store.steampowered.com/join/checkavail/'  # Replace with actual base URL

    payload = {
        'accountname': account_name,
        'count': 1,  # This value increments, indicating the request count
        'creationid': creation_session_id
    }

    try:
        response = session.post(base_url, data=payload, headers=ap_headers)
        if response.status_code == 200:
            result = response.json()
            return result
        else:
            print("HTTP request failed:", response.status_code)
            return None
    except Exception as e:
        print("An error occurred:", e)
        return None

def check_password_availability(account_name, password, ap_headers, session):
    base_url = 'https://store.steampowered.com/join/checkpasswordavail/'  # Replace with actual base URL

    payload = {
        'accountname': account_name,
        'password': password,
        'count': 1  # This value increments, indicating the request count
    }

    try:
        response = session.post(base_url, data=payload, headers=ap_headers)
        if response.status_code == 200:
            result = response.json()
            return result
        else:
            print("HTTP request failed:", response.status_code)
            return None
    except Exception as e:
        print("An error occurred:", e)
        return None