# shelved manual hcaptcha solving code, kept for reference, requires exceptionally good proxies

"""
All-in-One Steam hCaptcha Manual Solver with Oxylabs Proxy
Run this script and it will guide you through the setup.
"""

from playwright.sync_api import sync_playwright
from flask import Flask, render_template_string
import threading
import time
import platform
import sys

# Suppress urllib3 warnings for unverified HTTPS requests
import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# Configuration
STEAM_SITEKEY = "e18a349a-46c2-46a0-87a8-74be79345c92"
STEAM_REFERER = "https://store.steampowered.com/join/"
LOCAL_DOMAIN = "local-steam-captcha.com"
PORT = 5000

# Oxylabs Web Unblocker Proxy Configuration
PROXY_USERNAME = "sivasai_ZbBj3"
PROXY_PASSWORD = "Riya_1588789"
PROXY_ADDRESS = "unblock.oxylabs.io:60000"  # Oxylabs standard proxy port

def print_hosts_instructions():
    """Print instructions for adding hosts entry"""
    os_type = platform.system()
    
    print("\n" + "="*70)
    print("⚠️  SETUP REQUIRED: hCaptcha doesn't work on localhost")
    print("="*70)
    print("\nYou need to add this line to your hosts file:\n")
    print(f"    127.0.0.1    {LOCAL_DOMAIN}\n")
    
    if os_type == "Windows":
        hosts_path = r"C:\Windows\System32\drivers\etc\hosts"
        print("Windows hosts file location:")
        print(f"    {hosts_path}\n")
        print("Steps:")
        print("1. Open Notepad as Administrator")
        print(f"2. Open file: {hosts_path}")
        print(f"3. Add this line at the end: 127.0.0.1    {LOCAL_DOMAIN}")
        print("4. Save the file")
    elif os_type == "Darwin":  # macOS
        hosts_path = "/private/etc/hosts"
        print("macOS hosts file location:")
        print(f"    {hosts_path}\n")
        print("Steps:")
        print("1. Open Terminal")
        print(f"2. Run: sudo nano {hosts_path}")
        print(f"3. Add this line at the end: 127.0.0.1    {LOCAL_DOMAIN}")
        print("4. Press Ctrl+O to save, Ctrl+X to exit")
    else:  # Linux
        hosts_path = "/etc/hosts"
        print("Linux hosts file location:")
        print(f"    {hosts_path}\n")
        print("Steps:")
        print("1. Open Terminal")
        print(f"2. Run: sudo nano {hosts_path}")
        print(f"3. Add this line at the end: 127.0.0.1    {LOCAL_DOMAIN}")
        print("4. Press Ctrl+O to save, Ctrl+X to exit")
    
    print("\n" + "="*70)
    return hosts_path

def check_hosts_file():
    """Check if hosts file has been modified"""
    os_type = platform.system()
    
    if os_type == "Windows":
        hosts_path = r"C:\Windows\System32\drivers\etc\hosts"
    elif os_type == "Darwin":
        hosts_path = "/private/etc/hosts"
    else:
        hosts_path = "/etc/hosts"
    
    try:
        with open(hosts_path, 'r') as f:
            content = f.read()
            if LOCAL_DOMAIN in content:
                return True
    except Exception:
        pass
    return False

def create_flask_app():
    """Create Flask application"""
    app = Flask(__name__)
    
    HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>Steam hCaptcha Solver</title>
    <meta name="referrer" content="unsafe-url">
    <script src="https://js.hcaptcha.com/1/api.js?onload=onloadCallback&render=explicit" async defer></script>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #1b2838 0%, #2a475e 100%);
            color: #c7d5e0;
            min-height: 100vh;
            display: flex;
            justify-content: center;
            align-items: center;
            padding: 20px;
        }
        .container {
            background: rgba(22, 32, 45, 0.9);
            border-radius: 10px;
            padding: 40px;
            box-shadow: 0 10px 40px rgba(0,0,0,0.5);
            max-width: 600px;
            width: 100%;
        }
        h1 {
            color: #66c0f4;
            text-align: center;
            margin-bottom: 30px;
            font-size: 28px;
        }
        .info-box {
            background: #0e141b;
            padding: 15px;
            border-radius: 5px;
            margin-bottom: 25px;
            border-left: 4px solid #66c0f4;
        }
        .info-row {
            margin: 8px 0;
            font-size: 13px;
        }
        .info-label {
            color: #8f98a0;
            display: inline-block;
            width: 80px;
        }
        code {
            background: #1b2838;
            padding: 3px 8px;
            border-radius: 3px;
            color: #66c0f4;
            font-family: 'Courier New', monospace;
            font-size: 12px;
        }
        .proxy-badge {
            display: inline-block;
            background: #5c7e10;
            color: #fff;
            padding: 4px 10px;
            border-radius: 3px;
            font-size: 11px;
            margin-left: 10px;
        }
        #captcha-container {
            display: flex;
            justify-content: center;
            margin: 30px 0;
            min-height: 78px;
        }
        #status {
            padding: 15px;
            background: #16202d;
            border-radius: 5px;
            border: 1px solid #2a475e;
            text-align: center;
            margin-top: 20px;
            transition: all 0.3s ease;
        }
        #status.success {
            background: #5c7e10;
            border-color: #a4d007;
            color: #fff;
        }
        #status.error {
            background: #8b1a1a;
            border-color: #d32f2f;
            color: #fff;
        }
        .loading {
            display: inline-block;
            animation: pulse 1.5s ease-in-out infinite;
        }
        @keyframes pulse {
            0%, 100% { opacity: 1; }
            50% { opacity: 0.5; }
        }
        #token-display {
            display: none;
            margin-top: 20px;
            padding: 15px;
            background: #0e141b;
            border-radius: 5px;
        }
        #token-display h3 {
            color: #a4d007;
            margin-bottom: 10px;
            font-size: 16px;
        }
        #token-text {
            width: 100%;
            height: 80px;
            background: #1b2838;
            border: 1px solid #2a475e;
            border-radius: 3px;
            padding: 10px;
            color: #c7d5e0;
            font-family: 'Courier New', monospace;
            font-size: 11px;
            resize: none;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>🎮 Steam hCaptcha Solver <span class="proxy-badge">🔒 PROXY</span></h1>
        
        <div class="info-box">
            <div class="info-row">
                <span class="info-label">Target:</span>
                <code>{{ referer }}</code>
            </div>
            <div class="info-row">
                <span class="info-label">Sitekey:</span>
                <code>{{ sitekey }}</code>
            </div>
            <div class="info-row">
                <span class="info-label">Proxy:</span>
                <code>Oxylabs Web Unblocker</code>
            </div>
        </div>
        
        <div id="captcha-container"></div>
        
        <div id="status">
            <span class="loading">⏳ Waiting for captcha to be solved...</span>
        </div>
        
        <div id="token-display">
            <h3>✓ Token Generated Successfully</h3>
            <textarea id="token-text" readonly></textarea>
        </div>
    </div>
    
    <script>
        let widgetId;
        const targetSitekey = '{{ sitekey }}';
        const targetReferer = '{{ referer }}';
        
        console.log('[hCaptcha] Initializing with Oxylabs proxy...');
        console.log('[hCaptcha] Sitekey:', targetSitekey);
        console.log('[hCaptcha] Referer:', targetReferer);
        
        function onloadCallback() {
            console.log('[hCaptcha] API loaded, rendering widget...');
            
            try {
                widgetId = hcaptcha.render('captcha-container', {
                    sitekey: targetSitekey,
                    callback: onCaptchaSolved,
                    'expired-callback': onExpired,
                    'error-callback': onError,
                    'endpoint': 'https://hcaptcha.com'
                });
                console.log('[hCaptcha] Widget rendered successfully');
            } catch(e) {
                console.error('[hCaptcha] Error rendering widget:', e);
                document.getElementById('status').innerHTML = '❌ Error loading captcha: ' + e.message;
                document.getElementById('status').className = 'error';
            }
        }
        
        function onCaptchaSolved(token) {
            console.log('[hCaptcha] ✓ Solved! Token length:', token.length);
            
            document.getElementById('status').innerHTML = 
                '<strong>✓ Captcha Solved Successfully!</strong><br>Token captured and ready.';
            document.getElementById('status').className = 'success';
            
            document.getElementById('token-display').style.display = 'block';
            document.getElementById('token-text').value = token;
            
            let tokenInput = document.createElement('input');
            tokenInput.type = 'hidden';
            tokenInput.id = 'h-captcha-response';
            tokenInput.name = 'h-captcha-response';
            tokenInput.value = token;
            document.body.appendChild(tokenInput);
            
            window.hcaptchaToken = token;
            window.captchaSolved = true;
            
            console.log('[hCaptcha] Token stored and ready for extraction');
        }
        
        function onExpired() {
            console.log('[hCaptcha] Token expired');
            document.getElementById('status').innerHTML = '⚠️ Token expired. Please solve again.';
            document.getElementById('status').className = '';
            window.captchaSolved = false;
        }
        
        function onError(err) {
            console.error('[hCaptcha] Error:', err);
            document.getElementById('status').innerHTML = '❌ Error: ' + err;
            document.getElementById('status').className = 'error';
        }
    </script>
</body>
</html>
    """
    
    @app.route('/')
    def index():
        return render_template_string(HTML_TEMPLATE, sitekey=STEAM_SITEKEY, referer=STEAM_REFERER)
    
    return app

def start_server():
    """Start Flask server in background thread"""
    app = create_flask_app()
    app.run(host='0.0.0.0', port=PORT, debug=False, use_reloader=False)


def solve_captcha():
    """Launch Playwright with Oxylabs proxy and solve captcha"""
    url = f"http://{LOCAL_DOMAIN}:{PORT}"
    
    print("\n[*] Launching browser with Oxylabs proxy...")
    print(f"[*] Proxy: {PROXY_ADDRESS}")
    print(f"[*] URL: {url}")
    
    with sync_playwright() as p:
        # Launch browser WITHOUT proxy for localhost traffic
        # Oxylabs proxy will only be used for external hCaptcha requests via JavaScript
        browser = p.chromium.launch(
            headless=False,
            args=[
                '--disable-blink-features=AutomationControlled',
                '--disable-dev-shm-usage',
                '--no-sandbox',
                '--ignore-certificate-errors',
                '--ignore-certificate-errors-spki-list',
                '--disable-web-security'
            ]
        )
        
        # Create context with realistic settings
        # Oxylabs requires SSL verification to be disabled
        context = browser.new_context(
            viewport={'width': 1280, 'height': 900},
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36',
            ignore_https_errors=True,
            extra_http_headers={
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.5',
                'Connection': 'keep-alive'
            }
        )
        
        # Remove automation indicators
        context.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });
        """)
        
        page = context.new_page()
        
        # Intercept hCaptcha API requests and route them through Oxylabs proxy
        def handle_route(route):
            """Intercept requests and route hCaptcha through Oxylabs proxy"""
            request = route.request
            route_handled = False
            
            # Check if this is an hCaptcha request
            if 'hcaptcha.com' in request.url or 'hcaptcha' in request.url.lower():
                print(f"[*] Intercepted hCaptcha request: {request.url[:80]}...")
                try:
                    # Make the request through Oxylabs proxy
                    proxies = {
                        'http': f'http://{PROXY_USERNAME}:{PROXY_PASSWORD}@{PROXY_ADDRESS}',
                        'https': f'https://{PROXY_USERNAME}:{PROXY_PASSWORD}@{PROXY_ADDRESS}',
                    }
                    
                    import requests
                    
                    # Prepare headers - remove problematic headers
                    headers = dict(request.headers)
                    # Remove headers that might cause issues
                    headers.pop('Host', None)
                    headers.pop('Connection', None)
                    headers.pop('Content-Length', None)
                    
                    resp = requests.request(
                        method=request.method,
                        url=request.url,
                        headers=headers,
                        data=request.post_data,
                        proxies=proxies,
                        verify=False,
                        timeout=30
                    )
                    
                    # Prepare response headers - remove problematic ones
                    response_headers = dict(resp.headers)
                    # Remove headers that might conflict
                    response_headers.pop('Content-Encoding', None)
                    response_headers.pop('Transfer-Encoding', None)
                    
                    # Fulfill the route with the proxied response
                    route.fulfill(
                        status=resp.status_code,
                        headers=response_headers,
                        body=resp.content
                    )
                    route_handled = True
                except Exception as e:
                    print(f"[!] Proxy error for hCaptcha: {str(e)}")
                    # Only continue if fulfill failed
                    if not route_handled:
                        try:
                            route.continue_()
                            route_handled = True
                        except Exception:
                            pass
            
            # Non-hCaptcha requests use direct connection
            if not route_handled:
                try:
                    route.continue_()
                except Exception:
                    pass
        
        # Enable request interception
        page.route('**/*', handle_route)
        
        try:
            print(f"[*] Navigating to {url}...")
            print("[*] Local traffic will bypass proxy")
            print("[*] hCaptcha requests will use Oxylabs proxy")
            
            # Change to 'load' instead of 'networkidle' and increase timeout
            page.goto(url, wait_until='load', timeout=60000)
            
            # Give page a moment to settle
            time.sleep(2)
            
            # Wait for hCaptcha iframe to load
            print("[*] Waiting for hCaptcha widget to load...")
            page.wait_for_selector('iframe[src*="hcaptcha.com"]', timeout=20000)
            print("[✓] hCaptcha widget loaded successfully")
            print("[✓] hCaptcha traffic is being routed through Oxylabs proxy\n")
            
        except Exception as e:
            print(f"[!] Error loading page: {str(e)}")
            print("\n[DEBUG] Attempting to diagnose the issue...")
            
            # Try to get page content to see if it loaded
            try:
                content = page.content()
                if len(content) > 100:
                    print("[✓] Page loaded but iframe didn't appear in time")
                    print("[*] Continuing anyway...")
                else:
                    print("[!] Page failed to load completely")
                    browser.close()
                    return None
            except Exception:
                print(f"[!] Make sure you've added '{LOCAL_DOMAIN}' to your hosts file!")
                print("[!] Also verify your Oxylabs proxy credentials are correct")
                browser.close()
                return None
        
        print("="*70)
        print("🔒 SOLVE THE CAPTCHA MANUALLY IN THE BROWSER WINDOW")
        print("="*70)
        print(f"   Target Site: {STEAM_REFERER}")
        print(f"   Sitekey: {STEAM_SITEKEY}")
        print("   Proxy: Oxylabs Web Unblocker (for hCaptcha only)")
        print("="*70)
        print("\n[*] Waiting for you to solve the captcha...")
        print("    (Timeout: 10 minutes)\n")
        
        # Wait for token with timeout (10 minutes)
        try:
            page.wait_for_selector('#h-captcha-response', timeout=600000)
            
            # Small delay for everything to settle
            time.sleep(1)
            
            # Extract token
            token = page.evaluate("""
                () => {
                    return window.hcaptchaToken || 
                           document.getElementById('h-captcha-response')?.value ||
                           document.querySelector('[name="h-captcha-response"]')?.value;
                }
            """)
            
            if token and len(token) > 0:
                print("\n" + "="*70)
                print("✓ SUCCESS! Captcha solved and token captured")
                print("="*70)
                print(f"Token Length: {len(token)} characters")
                print(f"Token Preview: {token[:70]}...")
                print(f"\n{'='*70}")
                print("FULL TOKEN:")
                print(f"{'='*70}")
                print(token)
                print("="*70 + "\n")
                
                # Keep browser open briefly
                time.sleep(3)
                browser.close()
                return token
            else:
                raise Exception("Token element found but value is empty")
        
        except Exception as e:
            print(f"\n[!] Error: {str(e)}")
            print("[!] Failed to capture token or timeout occurred")
            
            # Try fallback extraction
            try:
                token = page.evaluate("() => window.hcaptchaToken")
                if token:
                    print("[✓] Recovered token from window object")
                    browser.close()
                    return token
            except Exception:
                pass
            
            browser.close()
            return None




def main():
    """Main execution function"""
    print("\n")
    print("="*70)
    print(" "*10 + "Steam hCaptcha Manual Solver with Oxylabs Proxy")
    print("="*70)
    
    # Display proxy info
    print("\n[*] Proxy Configuration:")
    print(f"    Server: {PROXY_ADDRESS}")
    print(f"    Username: {PROXY_USERNAME}")
    print("    Type: Oxylabs Web Unblocker\n")
    
    # Check if hosts file is configured
    if not check_hosts_file():
        print_hosts_instructions()
        
        print("\n" + "="*70)
        response = input(f"\nHave you added '{LOCAL_DOMAIN}' to your hosts file? (yes/no): ").lower()
        
        if response != 'yes':
            print("\n[!] Please configure your hosts file first, then run this script again.")
            sys.exit(1)
        
        # Verify again after user confirmation
        if not check_hosts_file():
            print(f"\n[!] Warning: Could not detect '{LOCAL_DOMAIN}' in hosts file.")
            print("[!] Make sure you saved the file correctly.")
            proceed = input("\nProceed anyway? (yes/no): ").lower()
            if proceed != 'yes':
                sys.exit(1)
    else:
        print("[✓] Hosts file configured correctly")
        print(f"[✓] Domain '{LOCAL_DOMAIN}' is mapped to 127.0.0.1")
    
    # Start Flask server in background
    print(f"\n[*] Starting Flask server on port {PORT}...")
    server_thread = threading.Thread(target=start_server, daemon=True)
    server_thread.start()
    
    # Wait for server to start
    time.sleep(3)
    print(f"[✓] Server running at http://{LOCAL_DOMAIN}:{PORT}")
    
    # Start solving process
    print("\n[*] Starting captcha solver with Oxylabs proxy...")
    token = solve_captcha()
    
    # Display results
    if token:
        print("\n" + "="*70)
        print("SUCCESS! Token is ready to use")
        print("="*70)
        print("\nYou can now submit this token to: {STEAM_REFERER}")
        print("\nUse this in your code as 'generated_pass_UUID':")
        print(f"{token}")
        print("\n" + "="*70)
    else:
        print("\n" + "="*70)
        print("FAILED to capture token")
        print("="*70)
        print("\nPossible issues:")
        print("1. Hosts file not configured correctly")
        print("2. Captcha was not solved in time")
        print("3. Oxylabs proxy credentials are incorrect")
        print("4. Network/CORS issues")
        print("\nTry running the script again.")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n[!] Interrupted by user. Exiting...")
        sys.exit(0)
    except Exception as e:
        print(f"\n[!] Unexpected error: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
