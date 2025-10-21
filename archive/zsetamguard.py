
from zdatabaseutils import update_secrets, update_steamguard_status
from zguardemailutils import get_steam_authenticator_code, build_steamguard_command
import sqlite3
import time
import pyautogui
import pygetwindow as gw
import json
import os


def add_steamguard(email, refresh_token, client_id, steamguardproxy):
    username, password = get_steam_account_credentials(email)
    if not username or not password:
        print(f"Steam account with email {email} not found in the database.")
        return
    print(f'username: {username}, password: {password}')

    os.startfile("C:\\Windows\\System32\\cmd.exe")

    time.sleep(1)

    cmd_window = gw.getWindowsWithTitle(r"C:\Windows\System32\cmd.exe")
    if not cmd_window:
        return False
    
    cmd_window[0].activate()
    time.sleep(0.2)
    if steamguardproxy!=0:
        proxy_command = build_steamguard_command(steamguardproxy)
        pyautogui.write(proxy_command)

    else:
        pyautogui.write("steamGuard linker")
    pyautogui.press("enter")

    time.sleep(1.5)
    cmd_window[0].activate()
    pyautogui.write(username)
    pyautogui.press("enter")

    time.sleep(0.5)

    pyautogui.write(password)
    pyautogui.press("enter")

    time.sleep(7)
    # by the point its retuned the steamguard cli will be ready
    auth_code = get_steam_authenticator_code(email, refresh_token, client_id)

    if not auth_code:
        print("Failed to retrieve Steam Guard auth code.")   # production code
        return False
    else:
        auth_code = auth_code.upper()
    
    # For manual user input, ensure the entered auth code is in uppercase:
    # auth_code = str(input("Enter auth code: ")).upper()

    # activate the window again
    cmd_window[0].activate()

    pyautogui.press("enter")

    time.sleep(2)
    cmd_window[0].activate()
    pyautogui.write(auth_code)
    pyautogui.press("enter")

    time.sleep(2)

    # Look for the maFile with a max wait time of 30 seconds
    mafile_dir = r'C:\Users\tempS\AppData\Roaming\steamguard-cli\maFiles'
    manifest_path = os.path.join(mafile_dir, 'manifest.json')
    start_time = time.time()

    # Loop to wait up to 30 seconds for username entry in manifest.json
    while time.time() - start_time < 15:
        # Check if manifest.json exists
        if os.path.exists(manifest_path):
            try:
                # Load the manifest.json
                with open(manifest_path, 'r', encoding='utf-8') as manifest_file:
                    manifest_data = json.load(manifest_file)

                # Look for the matching username in manifest.json entries
                matching_entry = next(
                    (entry for entry in manifest_data.get('entries', []) if entry.get('account_name') == username),
                    None
                )

                # If matching entry is found, check for corresponding maFile
                if matching_entry:
                    mafile_path = os.path.join(mafile_dir, matching_entry['filename'])
                    
                    # Verify if the corresponding maFile exists
                    if os.path.exists(mafile_path):
                        # Process maFile data if found
                        try:
                            with open(mafile_path, 'r', encoding='utf-8') as file:
                                mafile_data = json.load(file)
                                identity_secret = mafile_data.get('identity_secret', '')
                                shared_secret = mafile_data.get('shared_secret', '')
                                
                                # Update secrets and steamguard status
                                update_secrets(email, identity_secret, shared_secret)
                                update_steamguard_status(email, True)
                                print("Steam Guard linker completed successfully!")
                                time.sleep(10)
                                cmd_window[0].close()  # Close the command window
                                return True
                        except json.JSONDecodeError:
                            print(f"Error reading maFile for username: {username}")
                        except Exception as e:
                            print(f"An error occurred while processing maFile: {e}")
                        return False
                else:
                    print(f"Username {username} not found in manifest.json.")
            except json.JSONDecodeError:
                print("Error reading manifest.json.")
            except Exception as e:
                print(f"An error occurred while processing manifest.json: {e}")
            
        time.sleep(1)

    print(f"Username {username} not found in manifest.json or maFile within the 30-second wait time.")
    return False




def get_steam_account_credentials(email_id, db_path="database.db"):
    try:
        # Connect to the SQLite database
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

        # Execute the query
        cursor.execute("SELECT username, password FROM steam_accounts WHERE email_id = ?", (email_id,))
        result = cursor.fetchone()

        # Close the connection
        conn.close()

        # If a result is found, return username and password separately
        if result:
            return result[0], result[1]  # Unpack username and password
        else:
            return None, None  # If no match is found, return (None, None)

    except sqlite3.Error as e:
        print(f"An error occurred: {e}")
        return None, None

def format_proxy_for_steamguard(proxy):
    # Remove the "socks5://" prefix
    proxy = proxy.replace("socks5://", "")
    
    # Split the proxy string into the main components
    user_pass, address = proxy.split('@')
    username, password = user_pass.split(':')
    
    # Format the result
    formatted_proxy = f"{address};{username};{password}"
    return formatted_proxy
