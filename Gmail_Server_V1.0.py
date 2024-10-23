from fastapi import FastAPI, HTTPException
import imaplib
import email
import re
import time

app = FastAPI()

# Configuration for your email account
EMAIL = "sivasai2207@gmail.com"
PASSWORD = "vpgbndipkzluifsh"  # Use an app password if using Gmail
IMAP_SERVER = "imap.gmail.com"
IMAP_PORT = 993  # Standard port for IMAP over SSL


def connect_to_email():
    """Helper function to connect and login to the email server."""
    try:
        conn = imaplib.IMAP4_SSL(IMAP_SERVER, IMAP_PORT)
        conn.login(EMAIL, PASSWORD)
        return conn
    except imaplib.IMAP4.error as e:
        raise HTTPException(status_code=500, detail=f"Login failed: {e}")


def fetch_latest_email(conn):
    """Fetches the latest email from the inbox."""
    try:
        # Select the mailbox you want to fetch emails from (INBOX)
        conn.select("INBOX")

        # Search for all emails
        result, data = conn.search(None, "ALL")

        if result != "OK":
            raise HTTPException(status_code=500, detail="Could not retrieve emails.")

        # Get the latest email ID
        latest_email_id = data[0].split()[-1]

        # Fetch the latest email
        result, msg_data = conn.fetch(latest_email_id, "(RFC822)")

        if result != "OK":
            raise HTTPException(status_code=500, detail="Could not fetch the latest email.")

        # Parse the email
        raw_email = msg_data[0][1]
        msg = email.message_from_bytes(raw_email)

        return msg
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching email: {e}")


@app.get("/latest-duckduckgo-link/")
def get_latest_duckduckgo_link():
    retries = 3  # Maximum number of retries
    for attempt in range(retries):
        try:
            conn = connect_to_email()
            msg = fetch_latest_email(conn)

            # Check the email content for DuckDuckGo link
            if msg.is_multipart():
                for part in msg.walk():
                    if part.get_content_type() == "text/plain":
                        body = part.get_payload(decode=True).decode()
            else:
                body = msg.get_payload(decode=True).decode()

            duckduckgo_links = re.findall(r'https?://duckduckgo\.com/email/[^\s]+', body)

            # Clean up and close the connection
            conn.close()
            conn.logout()

            if duckduckgo_links:
                return {"link": duckduckgo_links[0]}

            print(f"No DuckDuckGo link found, retrying in 5 seconds... ({attempt + 1}/{retries})")
            time.sleep(5)  # Sleep for 5 seconds before trying again

        except Exception as e:
            print(f"Error occurred: {e}")
            time.sleep(5)

    raise HTTPException(status_code=500, detail="Could not find DuckDuckGo link after 3 attempts")


@app.get("/latest-steam-verification-link/")
def get_latest_steam_verification_link():
    retries = 3  # Maximum number of retries
    for attempt in range(retries):
        try:
            conn = connect_to_email()
            msg = fetch_latest_email(conn)

            # Check the email content for Steam verification link
            if msg.is_multipart():
                for part in msg.walk():
                    if part.get_content_type() == "text/plain":
                        body = part.get_payload(decode=True).decode()
            else:
                body = msg.get_payload(decode=True).decode()

            # Look for the specific Steam verification message
            if "To continue creating your new Steam account, please verify your email address below." in body:
                verification_link = re.search(r'https?://[^\s]+', body)
                if verification_link:
                    conn.close()
                    conn.logout()
                    return {"link": verification_link.group(0)}

            print(f"No Steam verification link found, retrying in 5 seconds... ({attempt + 1}/{retries})")
            time.sleep(5)

        except Exception as e:
            print(f"Error occurred: {e}")
            time.sleep(5)

    raise HTTPException(status_code=500, detail="Could not find Steam verification link after 3 attempts")


@app.get("/latest-add-steam-authenticator-code/")
def get_latest_steam_authenticator_code():
    retries = 3  # Maximum number of retries
    for attempt in range(retries):
        try:
            conn = connect_to_email()
            msg = fetch_latest_email(conn)

            # Check the email content for the authenticator code
            if msg.is_multipart():
                for part in msg.walk():
                    if part.get_content_type() == "text/plain":
                        body = part.get_payload(decode=True).decode()
            else:
                body = msg.get_payload(decode=True).decode()

            # Look for the specific authenticator message
            if "Please provide the following code to your mobile app to complete adding your authenticator" in body:
                code_match = re.search(r'([A-Z0-9]{6})', body)  # Assuming the code is 6 alphanumeric characters
                if code_match:
                    conn.close()
                    conn.logout()
                    return {"code": code_match.group(0)}

            print(f"No Steam authenticator code found, retrying in 5 seconds... ({attempt + 1}/{retries})")
            time.sleep(5)

        except Exception as e:
            print(f"Error occurred: {e}")
            time.sleep(5)

    raise HTTPException(status_code=500, detail="Could not find Steam authenticator code after 3 attempts")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
