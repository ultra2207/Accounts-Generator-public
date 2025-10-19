import random
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from tqdm import tqdm
from bs4 import BeautifulSoup
import sys
sys.path.insert(0, r"C:\Users\Sivasai\Documents\GitHub\Accounts-Generator")
from utils.utils import (
    get_new_session_and_proxy, get_headers, generate_random_account_name,
    generate_random_password, get_headers_ap,
    check_account_name_availability, check_password_availability
)
from utils.icloud_email_utils import icloud_verify_email_url
from pynocaptcha import HcaptchaCracker
from fake_useragent import UserAgent
from database.db_utils import (
    update_email_used_status,
    get_oldest_unused_email,
    update_email_verification_status,
    insert_steam_account
)


def create_account_thread(use_proxy=True, retries=3):
    main_retry_count = 0

    email_json = get_oldest_unused_email()
    if email_json:
            email_address = email_json["email_id"]
            icloud_mail = email_json["icloud_mail"]
    else:
        print("No available email found!")
        return
    
    while main_retry_count < retries:
        ua = UserAgent()
        useragent = ua.random
        
        try:           
            session, proxy_url = get_new_session_and_proxy()

            headers = get_headers(useragent)
            url = "https://store.steampowered.com/join/"
            params = {
                "": "",
                "snr": "1_60_4__62"
            }
            max_retries = 3
            retry_count = 0
            init_id = None
            while retry_count < max_retries:
                try:
                    response = session.get(url, headers=headers, params=params)
                    soup = BeautifulSoup(response.content, "html.parser")
                    init_id_input = soup.find("input", {"id": "init_id"})
                    if init_id_input is None:
                        raise Exception("init_id input field not found in response")
                    init_id = init_id_input.get("value")
                    if not init_id:
                        raise Exception("init_id value is empty or missing")
                    break
                except Exception as e:
                    print(f"Failed to open login page: {str(e)}")
                    retry_count += 1
                    if retry_count < max_retries:
                        session, proxy_url = get_new_session_and_proxy()
                        print("Switching IP and retrying")
                    else:
                        raise Exception("Get init_id failed.")
            cookies = response.cookies.get_dict()
            cookie_str = '; '.join([f"{k}={v}" for k, v in cookies.items()])
            print(cookie_str)
            headers = get_headers(useragent, cookie_str)
            url = "https://store.steampowered.com/join/refreshcaptcha/"

            data = {
                "hcaptcha": "1",
                "count": "1"
            }
            response = session.post(url, headers=headers, data=data)
            response_json = response.json()
            print(f'Refresh Captcha Response: {response_json}')
            gid = response_json['gid']
            HcaptchaResponse = solve_Hcaptcha_nocaptcha(proxy_url)
            print(f'HcaptchaResponse: {HcaptchaResponse[:20]}')
            if not HcaptchaResponse:
                raise Exception("Failed to solve hCaptcha - returned None")
            headers = get_headers(useragent, cookie_str)
            url = "https://store.steampowered.com/join/ajaxverifyemail"
            data = {
                "email": email_address,
                "captchagid": gid,
                "captcha_text": HcaptchaResponse,
                "elang": '0',
                "init_id": init_id,
                "guest": "false"
            }
            response = session.post(url, headers=headers, data=data)

            # here email_address is used check
            if response.json()['success'] == 1:
                sessionid = response.json()['sessionid']
                print(sessionid)
                update_email_used_status(email_address, True)
                ajax_retry_count = 0
                while ajax_retry_count < retries:
                    try:
                        ajax_check_email_verified(sessionid, cookie_str, session, useragent, email_address, icloud_mail)
                        break
                    except Exception as e:
                        print(f'Error during ajax process: {str(e)}')
                        time.sleep(5)
                        ajax_retry_count += 1
            else:
                print(response.text)
                raise Exception("Captcha verification failed")
            print(response.text)
            session.close()

            break
        except Exception as e:
            print(f"Error in main: {str(e)}")
            main_retry_count += 1
            if main_retry_count >= retries:
                session.close()


def solve_Hcaptcha_nocaptcha(proxy_url=None):
    cracker = HcaptchaCracker(
        show_ad=False,
        debug=True,
        user_token="e39753d8-331c-47c3-8ab9-baa984da2aac",
        sitekey="e18a349a-46c2-46a0-87a8-74be79345c92",
        referer="https://store.steampowered.com/join/",
    )
    
    try:
        response = cracker.crack()
        
        if response is None:
            raise Exception("Captcha solver returned None - possible API error or rate limit")
        
        if "generated_pass_UUID" not in response:
            raise Exception(f"No generated_pass_UUID in response: {response}")
        
        return response["generated_pass_UUID"]
    except Exception as e:
        print(f"Error solving hCaptcha: {str(e)}")
        return None
    

def solve_Hcaptcha_manual(proxy_url=None):
    """
    Opens a local HTML page with hCaptcha widget that tricks hCaptcha into thinking it's on Steam's domain.
    Returns the h-captcha-response token after user completes the challenge.
    
    Args:
        proxy_url: Optional proxy URL to use for the browser connection
                  Format: http://username:password@host:port or http://host:port
    """
    from playwright.sync_api import sync_playwright
    from urllib.parse import urlparse
    import tempfile
    import os
    
    print("\n🌐 Setting up manual hCaptcha solver with domain spoofing...")
    print("Please solve the captcha in the browser window.")
    
    captcha_token = None
    
    # Create HTML page with hCaptcha widget and domain spoofing
    sitekey = "e18a349a-46c2-46a0-87a8-74be79345c92"
    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Steam Account - Solve hCaptcha</title>
        <base href="https://store.steampowered.com/join/">
        <script>
            // Domain spoofing - inject BEFORE hCaptcha loads
            (function() {{
                // Create a fake location object
                const fakeLocation = {{
                    ancestorOrigins: {{}},
                    hash: "",
                    host: "store.steampowered.com",
                    hostname: "store.steampowered.com",
                    href: "https://store.steampowered.com/join/?snr=1_60_4__62",
                    origin: "https://store.steampowered.com",
                    pathname: "/join/",
                    port: "",
                    protocol: "https:",
                    search: "?snr=1_60_4__62",
                    toString: function() {{ return this.href; }},
                    valueOf: function() {{ return this.href; }}
                }};
                
                // Override document.location getter
                try {{
                    Object.defineProperty(document, 'location', {{
                        get: function() {{ return fakeLocation; }},
                        set: function() {{ }}
                    }});
                }} catch(e) {{
                    console.log('Could not override document.location');
                }}
                
                // Override window.location.hostname getter specifically
                try {{
                    Object.defineProperty(window.location, 'hostname', {{
                        get: function() {{ return 'store.steampowered.com'; }}
                    }});
                }} catch(e) {{}}
                
                try {{
                    Object.defineProperty(window.location, 'host', {{
                        get: function() {{ return 'store.steampowered.com'; }}
                    }});
                }} catch(e) {{}}
                
                try {{
                    Object.defineProperty(window.location, 'origin', {{
                        get: function() {{ return 'https://store.steampowered.com'; }}
                    }});
                }} catch(e) {{}}
                
                // Override document.domain
                try {{
                    Object.defineProperty(document, 'domain', {{
                        get: function() {{ return 'steampowered.com'; }},
                        set: function() {{ }}
                    }});
                }} catch(e) {{
                    console.log('Could not override document.domain');
                }}
                
                // Override document.referrer
                Object.defineProperty(document, 'referrer', {{
                    get: function() {{ return 'https://store.steampowered.com/'; }}
                }});
                
                console.log('Domain spoofing initialized');
                console.log('Effective hostname:', window.location.hostname);
            }})();
        </script>
        <script src="https://js.hcaptcha.com/1/api.js" async defer></script>
        <style>
            body {{
                font-family: 'Motiva Sans', Arial, sans-serif;
                background: linear-gradient(135deg, #1b2838 0%, #2a475e 100%);
                display: flex;
                flex-direction: column;
                align-items: center;
                justify-content: center;
                min-height: 100vh;
                margin: 0;
                color: white;
            }}
            .container {{
                background: rgba(27, 40, 56, 0.95);
                padding: 40px;
                border-radius: 3px;
                box-shadow: 0 0 50px rgba(0, 0, 0, 0.5);
                text-align: center;
                border: 1px solid #3d4e5e;
            }}
            h1 {{
                color: #66c0f4;
                margin-bottom: 10px;
                font-size: 28px;
            }}
            .steam-logo {{
                font-weight: bold;
                color: #66c0f4;
            }}
            .instructions {{
                color: #b8b6b4;
                margin-bottom: 30px;
                font-size: 14px;
            }}
            #status {{
                margin-top: 20px;
                padding: 15px;
                border-radius: 3px;
                font-weight: bold;
                font-size: 14px;
            }}
            .success {{
                background-color: #5c7e10;
                color: #d2e885;
                border: 1px solid #7fa32e;
            }}
            .waiting {{
                background-color: #8f6a1e;
                color: #ffe7a1;
                border: 1px solid #c98b1f;
            }}
            .h-captcha {{
                display: inline-block;
                margin: 20px 0;
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <h1><span class="steam-logo">Steam</span> Account Creation</h1>
            <p class="instructions">Complete the security check below to continue</p>
            
            <form id="captcha-form" onsubmit="return false;">
                <div class="h-captcha" 
                     data-sitekey="{sitekey}" 
                     data-callback="onCaptchaSuccess"
                     data-theme="dark"></div>
            </form>
            
            <div id="status" class="waiting">⏳ Waiting for captcha verification...</div>
        </div>

        <script>
            function onCaptchaSuccess(token) {{
                console.log('Captcha solved! Token:', token.substring(0, 50) + '...');
                document.getElementById('status').className = 'success';
                document.getElementById('status').textContent = '✓ Captcha verified! Token captured.';
                
                // Store token in a global variable that Playwright can read
                window.captchaToken = token;
                
                // Also log it for manual copy if needed
                console.log('Full token:', token);
            }}
            
            // Log when hCaptcha is ready
            console.log('hCaptcha widget initialized with sitekey: {sitekey}');
        </script>
    </body>
    </html>
    """
    
    try:
        # Create temporary HTML file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.html', delete=False, encoding='utf-8') as f:
            f.write(html_content)
            html_file = f.name
        
        print(f"📄 Created temporary HTML file: {html_file}")
        
        with sync_playwright() as p:
            # Launch browser in headed mode so user can interact
            browser_launch_args = {"headless": False}
            
            # Parse and configure proxy if provided
            if proxy_url:
                print("Configuring proxy...")
                try:
                    parsed = urlparse(proxy_url)
                    proxy_config = {
                        "server": f"{parsed.scheme}://{parsed.hostname}:{parsed.port}"
                    }
                    
                    # Add authentication if present
                    if parsed.username and parsed.password:
                        proxy_config["username"] = parsed.username
                        proxy_config["password"] = parsed.password
                        print(f"Using proxy: {parsed.scheme}://{parsed.hostname}:{parsed.port} (with auth)")
                    else:
                        print(f"Using proxy: {proxy_config['server']}")
                    
                    browser_launch_args["proxy"] = proxy_config
                except Exception as e:
                    print(f"⚠ Failed to parse proxy URL: {e}. Continuing without proxy.")
            
            browser = p.chromium.launch(**browser_launch_args)
            
            # Create context with additional tricks to make hCaptcha think we're on Steam
            context = browser.new_context(
                viewport={'width': 1280, 'height': 720},
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                locale='en-US',
                timezone_id='America/New_York'
            )
            
            page = context.new_page()
            
            # Intercept requests and modify Referer header to Steam domain
            page.route("**/*", lambda route: route.continue_(headers={
                **route.request.headers,
                "Referer": "https://store.steampowered.com/join/",
                "Origin": "https://store.steampowered.com"
            }))
            
            # Navigate to local HTML file
            file_url = f"file:///{html_file.replace(chr(92), '/')}"  # Convert backslashes for Windows
            print("📄 Loading captcha page...")
            page.goto(file_url)
            
            # Domain spoofing is already handled in the HTML itself
            print("✓ Domain spoofing active (injected via HTML)")
            print("⏳ Waiting for hCaptcha to load...")
            time.sleep(3)
            
            # Wait for hCaptcha iframe
            try:
                page.wait_for_selector('iframe[src*="hcaptcha.com"]', timeout=120000)
                print("✓ hCaptcha loaded. Please solve the captcha now...")
            except Exception:
                print("⚠ hCaptcha iframe not immediately visible.")
            
            # Function to check for captcha token
            def get_captcha_token():
                """Extract h-captcha-response token from the page"""
                try:
                    # First try to get from window.captchaToken
                    token = page.evaluate("() => window.captchaToken")
                    if token and len(token) > 50:
                        return token
                    
                    # Fallback: check textarea
                    token = page.evaluate("""
                        () => {
                            const textarea = document.querySelector('textarea[name="h-captcha-response"]');
                            return textarea ? textarea.value : null;
                        }
                    """)
                    return token if token and len(token) > 50 else None
                except Exception:
                    return None
            
            # Wait for user to solve captcha (with timeout)
            timeout = 120  # 120 seconds (2 minutes)
            start_time = time.time()
            check_interval = 1  # Check every second
            
            print("\n⌛ Waiting for you to solve the captcha...")
            print("   (Timeout in 120 seconds)")
            
            while time.time() - start_time < timeout:
                token = get_captcha_token()
                
                if token:
                    captcha_token = token
                    print("\n✓ hCaptcha solved successfully!")
                    print(f"   Token (first 50 chars): {token[:50]}...")
                    break
                
                # Show progress indicator
                elapsed = int(time.time() - start_time)
                if elapsed % 10 == 0 and elapsed > 0:
                    remaining = timeout - elapsed
                    print(f"   Still waiting... ({remaining}s remaining)")
                
                time.sleep(check_interval)
            
            if not captcha_token:
                print("\n✗ Timeout: Captcha was not solved within 120 seconds")
            
            # Keep browser open for a moment so user can see success
            if captcha_token:
                print("   Closing browser in 2 seconds...")
                time.sleep(2)
            
            browser.close()
        
        # Clean up temporary file
        try:
            os.unlink(html_file)
        except Exception:
            pass
            
    except Exception as e:
        print(f"\n✗ Error during manual captcha solving: {str(e)}")
        import traceback
        traceback.print_exc()
        return None
    
    return captcha_token


def ajax_check_email_verified(g_creationSessionID, cookie_str, session, useragent, email_address, icloud_mail):
    if not g_creationSessionID:
        return

    data = {'creationid': g_creationSessionID}
    url = 'https://store.steampowered.com/' + 'join/ajaxcheckemailverified'
    ap_headers = get_headers_ap(useragent, cookie_str)
    start_time = time.time()
    verified = False
    while True:
        # {
        #     "success": 36,
        # }
        if time.time() - start_time > 180:  # Exit loop after 3 minutes
            break
        response = session.post(url, data=data, headers=ap_headers)
        if response.ok:
            success = response.json()
            if success['success'] == 1 or verified:
                update_email_verification_status(email_address, True)
                account_name = generate_random_account_name()
                result = check_account_name_availability(account_name, g_creationSessionID, ap_headers, session)
                if result:
                    if result['bAvailable']:
                        print("Account name available:", account_name)
                    else:
                        print("Account name unavailable")
                        if 'rgSuggestions' in result and result['rgSuggestions']:
                            print("Suggested account names:", result['rgSuggestions'])
                            account_name = result['rgSuggestions'][0]
                else:
                    print("Unable to retrieve account name availability result")
                while True:
                    password = generate_random_password(random.randint(8, 12))

                    # Check password availability
                    password_result = check_password_availability(account_name, password, ap_headers, session)
                    if password_result:
                        if password_result['bAvailable']:
                            print("Password available:", password)
                            break  # Exit loop if password is available
                        else:
                            print("Password unavailable, generating a new password")
                create_steam_account(account_name, password, 1, g_creationSessionID, 0, False, cookie_str, session, email_address, useragent)
                break
            else:
                print('Waiting for email verification...') 
                # Call iCloud email verification function
                if icloud_verify_email_url(icloud_mail, email_address, session, g_creationSessionID, useragent):
                    print("✓ Email verified successfully via iCloud")
                    verified = True
                else:
                    print("Retrying email verification...")
                time.sleep(2)
        else:
            time.sleep(5)




def create_steam_account(accountname, pass_word, lt, g_creationSessionID, g_embeddedAppID, g_bGuest, cookie_str, session, email_address, useragent):
    iAjaxCalls = 0  # Simulating ++iAjaxCalls
    ap_headers = get_headers_ap(useragent, cookie_str)
    data = {
        'accountname': accountname,
        'password': pass_word,
        'count': iAjaxCalls,
        'lt': lt,
        'creation_sessionid': g_creationSessionID,
        'embedded_appid': g_embeddedAppID,
        'guest': g_bGuest
    }

    url = 'https://store.steampowered.com/' + 'join/createaccount/'
    max_retries = 10
    delay = 10  # Starting delay in seconds

    for attempt in range(max_retries):
        try:
            response = session.post(url, data=data, headers=ap_headers)
            if response.ok:
                result = response.json()
                # Extract steam_id from the response if available, or generate placeholder
                steam_id = result.get('steamid', f'pending_{random.randint(10**15, 10**16 - 1)}')
                
                # Insert the Steam account into database
                db_insert_success = insert_steam_account(
                    steam_id=steam_id,
                    username=accountname,
                    password=pass_word,
                    email=email_address,
                    verified=0,  # Email verification will update this later
                    guard_enabled=0  # Steam Guard not enabled yet
                )
                
                if db_insert_success:
                    print(f'Account created successfully: {accountname}')
                    print('Steam account inserted into database.')
                else:
                    print('Account created but failed to insert into database.')
                
                return result
            else:
                print(f'Attempt {attempt + 1}: Failed with status code {response.status_code}. Retrying in {delay} seconds...')
        
        except Exception as e:
            print(f'Attempt {attempt + 1}: An error occurred: {str(e)}. Retrying in {delay} seconds...')
        
        # Wait before next retry and double the delay
        time.sleep(delay)
        delay *= 2

    print('Failed to create account after multiple attempts.')
    return None


def main():
    """Main entry point for the Steam account generator."""
    # Retrieve executor number
    executor_num = 1
    
    def task():
        create_account_thread()

    # Use context manager for proper cleanup
    with ThreadPoolExecutor(max_workers=executor_num) as executor:
        futures = [executor.submit(task) for _ in range(executor_num)]
        
        with tqdm(total=executor_num) as pbar:
            for future in as_completed(futures):
                try:
                    future.result()  # This will raise exceptions if any task failed
                except Exception as e:
                    print(f"Task failed with error: {e}")
                finally:
                    pbar.update(1)
    
    print("All tasks completed.")

if __name__ == "__main__":
    main()


