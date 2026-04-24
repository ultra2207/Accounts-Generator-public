import json
import os
import sqlite3
from difflib import SequenceMatcher
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
DB_FILE = str(ROOT_DIR / "database" / "database.db")
COOKIES_FOLDER = str(Path(__file__).resolve().parent / "hidemyemail_generator" / "cookies")

def calculate_similarity(str1, str2):
    """Calculate similarity ratio between two strings."""
    return SequenceMatcher(None, str1.lower(), str2.lower()).ratio()

def find_matching_mail_id(target_email, conn):
    """
    Find matching mail_id in database.
    First tries exact match, then similarity search if no exact match found.
    Returns (mail_id, match_type) or (None, None) if no match found.
    """
    cursor = conn.cursor()
    
    # Try exact match first
    cursor.execute("SELECT mail_id FROM icloud_mails WHERE mail_id = ?", (target_email,))
    result = cursor.fetchone()
    
    if result:
        return result[0], "exact"
    
    # No exact match, try similarity search
    print(f"⚠️  No exact match found for '{target_email}'. Performing similarity search...")
    
    cursor.execute("SELECT mail_id FROM icloud_mails")
    all_mail_ids = cursor.fetchall()
    
    if not all_mail_ids:
        print(f"❌ Database is empty. Cannot find match for '{target_email}'")
        return None, None
    
    # Find best match using similarity
    best_match = None
    best_ratio = 0.0
    similarity_threshold = 0.6  # 60% similarity threshold
    
    for (mail_id,) in all_mail_ids:
        ratio = calculate_similarity(target_email, mail_id)
        if ratio > best_ratio:
            best_ratio = ratio
            best_match = mail_id
    
    if best_ratio >= similarity_threshold:
        print(f"✓ Found similar match: '{best_match}' (similarity: {best_ratio:.2%})")
        return best_match, "similarity"
    else:
        print(f"❌ No similar match found for '{target_email}' (best match: '{best_match}' at {best_ratio:.2%})")
        return None, None

def reformat_cookie_file(cookie_file_path):
    """
    Reformat a single cookie file into a semicolon-separated cookie string.
    Supports the new browser-extension JSON export as well as legacy plain text.
    Returns the formatted cookie string or None if error.
    """
    if not os.path.exists(cookie_file_path):
        print(f"Cookie file not found: {cookie_file_path}")
        return None
    
    with open(cookie_file_path, 'r') as f:
        content = f.read().strip()
    
    # Check if it's already in cookie string format
    if '=' in content and not content.startswith('[') and not content.startswith('{'):
        print("  Cookies already in correct format")
        return content
    
    # Try to parse as JSON exported by the browser extension
    try:
        cookies_data = json.loads(content)
    except json.JSONDecodeError:
        print("  ❌ Cookie file is not in valid JSON format")
        return None
    
    if isinstance(cookies_data, dict):
        if "cookies" in cookies_data and isinstance(cookies_data["cookies"], list):
            cookies_data = cookies_data["cookies"]
        else:
            print("  ❌ Unsupported cookie JSON structure")
            return None

    if not isinstance(cookies_data, list):
        print("  ❌ Unsupported cookie JSON structure")
        return None

    # cookies_data is a list of dicts from EditThisCookie-style exports
    cookie_parts = []
    for cookie in cookies_data:
        if not isinstance(cookie, dict):
            continue

        name = cookie.get('name')
        value = cookie.get('value')
        if not name or value is None:
            continue

        cookie_parts.append(f"{name}={value}")
    
    if not cookie_parts:
        print("  ❌ No valid cookies found in JSON export")
        return None

    cookie_string = "; ".join(cookie_parts)
    return cookie_string

def process_all_cookies():
    """
    Process all cookie files in the cookies folder and update database.
    """
    if not os.path.exists(COOKIES_FOLDER):
        print(f"❌ Cookies folder not found: {COOKIES_FOLDER}")
        return
    
    # Get all .txt files in cookies folder
    cookie_files = [f for f in os.listdir(COOKIES_FOLDER) if f.endswith('.txt')]
    
    if not cookie_files:
        print(f"⚠️  No .txt files found in {COOKIES_FOLDER}")
        return
    
    print(f"Found {len(cookie_files)} cookie file(s) to process\n")
    
    # Connect to database
    conn = sqlite3.connect(DB_FILE)
    conn.execute('PRAGMA foreign_keys = ON;')
    
    success_count = 0
    skipped_count = 0
    
    for cookie_file in cookie_files:
        # Extract email from filename
        filename_without_ext = cookie_file[:-4]  # Remove .txt
        target_email = f"{filename_without_ext}@icloud.com"
        
        print(f"Processing: {cookie_file}")
        print(f"  Target email: {target_email}")
        
        # Find matching mail_id in database
        mail_id, match_type = find_matching_mail_id(target_email, conn)
        
        if not mail_id:
            print("  ⏭️  Skipping - no match found\n")
            skipped_count += 1
            continue
        
        if match_type == "exact":
            print(f"  ✓ Exact match found: {mail_id}")
        else:
            print(f"  ✓ Using similar match: {mail_id}")
        
        # Reformat cookie file
        cookie_file_path = os.path.join(COOKIES_FOLDER, cookie_file)
        cookie_string = reformat_cookie_file(cookie_file_path)
        
        if not cookie_string:
            print("  ⏭️  Skipping - failed to reformat cookies\n")
            skipped_count += 1
            continue
        
        # Update database
        try:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE icloud_mails SET cookie = ? WHERE mail_id = ?",
                (cookie_string, mail_id)
            )
            conn.commit()
            print("  ✓ Database updated successfully")
            print(f"  Cookie length: {len(cookie_string)} characters\n")
            success_count += 1
        except sqlite3.Error as e:
            print(f"  ❌ Database error: {e}\n")
            skipped_count += 1
    
    conn.close()
    
    print(f"\n{'='*60}")
    print("Processing complete!")
    print(f"  ✓ Successfully processed: {success_count}")
    print(f"  ⏭️  Skipped: {skipped_count}")
    print(f"  📁 Total files: {len(cookie_files)}")
    print(f"{'='*60}")

if __name__ == "__main__":
    process_all_cookies()