import random
import string
import json
from functools import lru_cache
from pathlib import Path
import requests
import sys
sys.path.insert(0, r"C:\Users\Sivasai\Documents\GitHub\Accounts-Generator")

import pycountry
from faker import Faker
from utils.logger import get_custom_logger

logger = get_custom_logger()

ROOT_DIR = Path(__file__).resolve().parents[1]
CHEAPEST_REGION_FILE = ROOT_DIR / "cheapest_farm_region.json"


@lru_cache(maxsize=1)
def get_cheapest_farm_country_code():
    """Resolve ISO2 country code from root cheapest_farm_region.json."""
    with open(CHEAPEST_REGION_FILE, "r", encoding="utf-8") as f:
        payload = json.load(f)

    country_raw = str(payload.get("country", "")).strip()
    if not country_raw:
        raise ValueError(
            f"Missing 'country' in {CHEAPEST_REGION_FILE}."
        )

    # Allow direct ISO2 values in json (e.g., RU, ID).
    if len(country_raw) == 2 and country_raw.isalpha():
        return country_raw.upper()

    alias_map = {
        "russia": "RU",
        "russian federation": "RU",
    }
    alias_hit = alias_map.get(country_raw.lower())
    if alias_hit:
        return alias_hit

    try:
        return pycountry.countries.lookup(country_raw).alpha_2
    except LookupError as exc:
        raise ValueError(
            f"Unable to resolve ISO2 code for country '{country_raw}' from {CHEAPEST_REGION_FILE}."
        ) from exc

def get_new_session_and_proxy(session_time=20, use_oxylab=False):
    session = requests.Session()
    
    if use_oxylab:
        # Use Oxylabs proxy - use http for both protocols
        USERNAME, PASSWORD = 'sivasai_ZbBj3', 'Riya_1588789'
        proxy_url = f'http://{USERNAME}:{PASSWORD}@unblock.oxylabs.io:60000'
        proxies = {
            'http': proxy_url,
            'https': proxy_url,
        }
        # Oxylabs requires SSL verification disabled
        session.verify = False
        # Add custom headers for Oxylabs
        session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
    else:
        # Use Suborbit proxy (original)
        country_code = get_cheapest_farm_country_code()
        proxy_ip_base = (
            "http://ultra2207_pool-custom_type-high_country-{country_code}_session-{session_id}_sesstime-{session_time}:Riya1588789@proxy.suborbit.al:1337"
        )

        # Generate a random session ID (16-character hex string)
        session_id = ''.join(random.choices(string.hexdigits[:16], k=16))

        # Format the proxy URL with the new session ID and session time
        proxy_url = proxy_ip_base.format(
            country_code=country_code,
            session_id=session_id,
            session_time=session_time
        )
        
        proxies = {
            "http": proxy_url,
            "https": proxy_url
        }

    session.proxies = proxies

    return session, proxy_url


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
            logger.warning("HTTP request failed:", response.status_code)
            return None
    except Exception as e:
        logger.error("An error occurred:", e)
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
            logger.warning("HTTP request failed:", response.status_code)
            return None
    except Exception as e:
        logger.error("An error occurred:", e)
        return None