
from zdatabaseutils import update_secrets, update_steamguard_status, create_steam_account_database
from zguardemailutils import get_steam_authenticator_code
import sqlite3
import wexpect
import json
import os


def add_steamguard(email, steamguardproxy, refresh_token, client_id, visible=False):
    username, password = get_steam_account_credentials(email)
    if not username or not password:
        print(f"Steam account with email {email} not found in the database.")
        return

    env = os.environ.copy()
    if steamguardproxy != 0:
        env['HTTP_PROXY'] = steamguardproxy
        env['HTTPS_PROXY'] = steamguardproxy

    try:
        # Start steamguard.exe using wexpect.spawn with the environment variables
        process = wexpect.spawn("steamguard setup")

        # Interact with the prompts
        process.expect("Enter username:")
        process.sendline(username)
        if visible:
            print(f"Sent username: {username}")

        process.expect("Enter password:")
        process.sendline(password)
        if visible:
            print("Sent password.")

        # Wait for the continue prompt
        process.expect("continue")
        process.sendline("")  # Send Enter to continue
        if visible:
            print("Sent continue command.")

        # Wait for auth code prompt and send it
        process.expect("Enter email code:")
        auth_code = input("Enter auth code: ")
        process.sendline(auth_code)
        if visible:
            print(f"Sent auth code: {auth_code}")

        # Wait for process to complete and read output
        process.expect(wexpect.EOF)
        output = process.before.decode('utf-8')
        if visible:
            print("Process output:")
            print(output)

        # Check for .maFile
        mafile_path = os.path.join(
            os.path.expanduser('~'), 
            'AppData/Roaming/steamguard-cli/maFiles', 
            f'{username}.maFile'
        )

        try:
            with open(mafile_path, 'r') as file:
                mafile_data = json.load(file)

                identity_secret = mafile_data.get('identity_secret', '')
                shared_secret = mafile_data.get('shared_secret', '')

                update_secrets(email, identity_secret, shared_secret)
                update_steamguard_status(email, True)
                print("Steam Guard setup completed successfully!")

        except FileNotFoundError:
            print(f"maFile not found for username: {username}")
        except json.JSONDecodeError:
            print(f"Error reading maFile for username: {username}")
        except Exception as e:
            print(f"An error occurred while processing maFile: {e}")

    except wexpect.ExceptionWexpect as e:
        print(f"Failed to execute steamguard command: {e}")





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
    


add_steamguard('romano.rebuild689@passmail.net', 0, 'refresh_token', 'client_id', visible=True)

# auth_code = get_steam_authenticator_code(email, refresh_token, client_id)