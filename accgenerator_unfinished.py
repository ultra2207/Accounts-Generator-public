import asyncio
import csv
from playwright.async_api import async_playwright
from fake_useragent import UserAgent
from zutils import get_steam_authenticator_code, get_steam_verification_link, create_username, generate_steam_password
from zemaildatabaseutils import update_created_successfully, update_email_used_status, get_oldest_unused_email, check_database, create_steam_account, update_email_verification_status, update_emails_database, update_shared_secret, update_steamguard_status
import random


ua = UserAgent()

# Path to the CSV file
CHROME_PATH = "C:/Program Files/Google/Chrome/Application/chrome.exe"
EXTENSION_PATH = r'C:\Users\tempS\OneDrive\Desktop\H\CaptchaExtension'
USER_DATA_DIRECTORY = r'C:\Users\tempS\OneDrive\Desktop\H\tmp\userdata'

import asyncio
import random

async def fill_passwords_if_necessary(page, password):
    # Wait for a random duration
    await asyncio.sleep(random.uniform(1, 2))

    # Check if the first password input exists
    password_input_1 = page.locator('//html/body/div[1]/div[7]/div[6]/div[3]/div[1]/div[2]/form/div/div/div[3]/div[1]/input')
    password_input_2 = page.locator('//html/body/div[1]/div[7]/div[6]/div[3]/div[1]/div[2]/form/div/div/div[4]/div[1]/input')
    done_button = page.locator('//html/body/div[1]/div[7]/div[6]/div[3]/div[1]/div[2]/form/div/div/div[5]/div/button/span')

    # Ensure the first password input exists
    if await password_input_1.count() > 0:
        # Input password
        await password_input_1.fill(password)

        # Repeat password
        if await password_input_2.count() > 0:
            await password_input_2.fill(password)

            # Wait for a random duration before clicking done
            await asyncio.sleep(random.uniform(1, 2))

            # Click done button if it exists
            if await done_button.count() > 0:
                await done_button.click()
    else:
        print("Password input field not found.")



async def main():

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

        # check if emails table is less than 3 if so add more emails
        email_count = check_database()
        if not email_count:
            update_emails_database()

        email_json = get_oldest_unused_email()
        
        if email_json:
            email_address = email_json["email_id"]
            refresh_token = email_json["refresh_token"]
            client_id = email_json["client_id"]
        
        else:
            print("No emails available")
            return


        # Input email from CSV into the email fields
        await page.fill('//html/body/div[1]/div[7]/div[6]/div[3]/div[1]/div[2]/form/div/div/div[2]/div/input', email_address)
        await page.fill('//html/body/div[1]/div[7]/div[6]/div[3]/div[1]/div[2]/form/div/div/div[3]/div/input', email_address)

        # Click on the "I agree" checkbox
        await page.click("#i_agree_check")

        # Click on the "Continue" button to submit the form
        await page.click('//html/body/div[1]/div[7]/div[6]/div[3]/div[1]/div[2]/form/div/div/div[6]/div[2]/button/span')

        update_email_used_status(email_address, True)

        # Generate username from email (split by dot)
        email_name = email_address.split('@')[0].split('.')[0]

        username = create_username(email_name)

        password = generate_steam_password(username)

        print(f'Password:{password}')

        create_steam_account(email_address, username, password)

        await asyncio.sleep(4)  # Wait a bit to ensure submission goes through

        #here get it from database

        verification_link = get_steam_verification_link(email_address, refresh_token, client_id) #go here in new page

        verification_page = await browser.new_page()
        await verification_page.goto(verification_link)
        
        # Wait for network idle and random delay
        await verification_page.wait_for_load_state('networkidle')

        update_email_verification_status(email_address, True)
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

        await asyncio.sleep(random.uniform(3,5))

        fill_passwords_if_necessary(page, password)

        update_created_successfully(email_address, True)
        
        # Optional: Add a final wait to ensure form submission
        await asyncio.sleep(5)

        # Close browser
        await browser.close()

        #save to json here and launch new python subprocess


# Run the main function
asyncio.run(main())