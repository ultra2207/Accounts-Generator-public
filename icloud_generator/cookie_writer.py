import json
import os

def reformat_cookies():
    cookie_file = os.path.join(os.path.dirname(__file__), 'hidemyemail-generator', 'cookie.txt')
    
    if not os.path.exists(cookie_file):
        print(f"Cookie file not found: {cookie_file}")
        return
    
    with open(cookie_file, 'r') as f:
        cookies_data = json.load(f)
    
    # cookies_data is a list of dicts
    cookie_parts = []
    for cookie in cookies_data:
        name = cookie['name']
        value = cookie['value']
        # value is already a string, but may have quotes; for cookie string, we use as is
        cookie_parts.append(f"{name}={value}")
    
    cookie_string = ";".join(cookie_parts)
    
    # Write back to the same file
    with open(cookie_file, 'w') as f:
        f.write(cookie_string)
    
    print(f"Reformatted cookies written to {cookie_file}")

if __name__ == "__main__":
    reformat_cookies()
    def reformat_cookies():
        cookie_file = os.path.join(os.path.dirname(__file__), 'hidemyemail-generator', 'cookie.txt')
        
        if not os.path.exists(cookie_file):
            print(f"Cookie file not found: {cookie_file}")
            return
        
        with open(cookie_file, 'r') as f:
            content = f.read().strip()
        
        # Check if it's already in cookie string format (contains = and ; but not JSON brackets)
        if '=' in content and not content.startswith('[') and not content.startswith('{'):
            print(f"Cookies are already in correct format: {cookie_file}")
            return
        
        # Try to parse as JSON
        try:
            cookies_data = json.loads(content)
        except json.JSONDecodeError:
            print(f"Cookie file is not in valid JSON format: {cookie_file}")
            return
        
        # cookies_data is a list of dicts
        cookie_parts = []
        for cookie in cookies_data:
            name = cookie['name']
            value = cookie['value']
            cookie_parts.append(f"{name}={value}")
        
        cookie_string = ";".join(cookie_parts)
        
        # Write back to the same file
        with open(cookie_file, 'w') as f:
            f.write(cookie_string)
        
        print(f"Reformatted cookies written to {cookie_file}")