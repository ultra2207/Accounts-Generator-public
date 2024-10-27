import asyncio
import csv
from playwright.async_api import async_playwright
from fake_useragent import UserAgent
from zutils import get_steam_authenticator_code, get_steam_verification_link, create_username, generate_steam_password
from zemaildatabaseutils import check_database, update_emails_database
import random


ua = UserAgent()

# Path to the CSV file
CSV_PATH = "unused_emails.csv"
CHROME_PATH = "C:/Program Files/Google/Chrome/Application/chrome.exe"
EXTENSION_PATH = r'C:\Users\tempS\OneDrive\Desktop\H\CaptchaExtension'
USER_DATA_DIRECTORY = r'C:\Users\tempS\OneDrive\Desktop\H\tmp\userdata'

async def get_email():
    # Read email addresses from CSV file
    with open(CSV_PATH, newline='') as csvfile:
        reader = csv.reader(csvfile)
        for row in reader:
            return row[0]  # Get the first email (assuming single column CSV)

async def main():
    email = await get_email()  # Fetch email from CSV
    if not email:
        print("No email found in CSV.")
        return

    # Set up Playwright with Chrome instead of Chromium
    async with async_playwright() as p:
        browser = await p.chromium.launch_persistent_context(
            #user_agent=ua.chrome,
            user_data_dir=USER_DATA_DIRECTORY,
            executable_path=CHROME_PATH,
            headless=False,
            args=[
                "--disable-blink-features=AutomationControlled",
                f"--load-extension={EXTENSION_PATH}",
                "--enable-automation",  # Sometimes needed
            ],
            ignore_default_args=["--disable-extensions"]  # Important!
        )
        
        page = await browser.new_page()
        
        # Go to the Steam join page
        await page.goto("https://store.steampowered.com/join")

        frame = page.frame_locator("iframe[src*='recaptcha']").nth(0)

        # Wait for the reCAPTCHA checkbox within the specific iframe to be attached and checked
        await frame.locator("#recaptcha-anchor").wait_for(state="attached")
        await frame.locator("#recaptcha-anchor[aria-checked='true']").wait_for(timeout=120000)  # 120000 ms = 120 seconds



        # Input email from CSV into the email fields
        await page.fill('//html/body/div[1]/div[7]/div[6]/div[3]/div[1]/div[2]/form/div/div/div[2]/div/input', email)
        await page.fill('//html/body/div[1]/div[7]/div[6]/div[3]/div[1]/div[2]/form/div/div/div[3]/div/input', email)

        # Click on the "I agree" checkbox
        await page.click("#i_agree_check")

        # Click on the "Continue" button to submit the form
        await page.click('//html/body/div[1]/div[7]/div[6]/div[3]/div[1]/div[2]/form/div/div/div[6]/div[2]/button/span')

        await asyncio.sleep(5)  # Wait a bit to ensure submission goes through

        verification_link = get_steam_verification_link() #go here in new page

        verification_page = await browser.new_page()
        await verification_page.goto(verification_link)
        
        # Wait for network idle and random delay
        await verification_page.wait_for_load_state('networkidle')
        await asyncio.sleep(random.uniform(1, 2))
        
        # Close verification page
        await verification_page.close()
        
        # Switch back to original page
        await page.bring_to_front()

        # Wait for Create Your Account title
        await page.wait_for_selector(
            "#account_form_box > div > div.section_title",
            state="visible",
            timeout=120000
        )

        # Generate username from email (split by dot)
        email_name = email.split('@')[0].split('.')[0]

        username = create_username(email_name)

        password = generate_steam_password(username)

        print(f'Password:{password}')
        await asyncio.sleep(random.uniform(0,1))

        # Input username
        await page.fill(
            '//html/body/div[1]/div[7]/div[6]/div[3]/div[1]/div[2]/form/div/div/div[2]/div[1]/input',
            username
        )
        await asyncio.sleep(random.uniform(0,1))
        # Input password
        await page.fill(
            '//html/body/div[1]/div[7]/div[6]/div[3]/div[1]/div[2]/form/div/div/div[3]/div[1]/input',
            password
        )

        # Repeat password
        await page.fill(
            '//html/body/div[1]/div[7]/div[6]/div[3]/div[1]/div[2]/form/div/div/div[4]/div[1]/input',
            password
        )
        await asyncio.sleep(random.uniform(1,2))
        # Click done button
        await page.click(
            '//html/body/div[1]/div[7]/div[6]/div[3]/div[1]/div[2]/form/div/div/div[5]/div/button/span'
        )

        await asyncio.sleep(random.uniform(1,2))
        # Input password
        await page.fill(
            '//html/body/div[1]/div[7]/div[6]/div[3]/div[1]/div[2]/form/div/div/div[3]/div[1]/input',
            password
        )

        # Repeat password
        await page.fill(
            '//html/body/div[1]/div[7]/div[6]/div[3]/div[1]/div[2]/form/div/div/div[4]/div[1]/input',
            password
        )
        await asyncio.sleep(random.uniform(1,2))
        # Click done button
        await page.click(
            '//html/body/div[1]/div[7]/div[6]/div[3]/div[1]/div[2]/form/div/div/div[5]/div/button/span'
        )

        # Optional: Add a final wait to ensure form submission
        await asyncio.sleep(5)

        # Close browser
        await browser.close()

        #save to json here and launch new python subprocess


# Run the main function
asyncio.run(main())