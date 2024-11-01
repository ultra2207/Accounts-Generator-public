import asyncio
from playwright.async_api import async_playwright
from fake_useragent import UserAgent
from zutils import (
    get_steam_authenticator_code, get_steam_verification_link,
    create_username, generate_steam_password
)
from zemaildatabaseutils import (
    update_created_successfully, update_email_used_status,
    get_oldest_unused_email, check_database, create_steam_account,
    update_email_verification_status, update_emails_database,
    update_shared_secret, update_steamguard_status
)
import random

# Set up user agent
ua = UserAgent()

# Paths for Chrome and Brave executables
BRAVE_PATH = r"C:\Users\tempS\AppData\Local\BraveSoftware\Brave-Browser\Application\brave.exe"
EXTENSION_PATH = r'C:\Users\tempS\OneDrive\Desktop\H\CapSolver'
USER_DATA_DIRECTORY = r'C:\Users\tempS\OneDrive\Desktop\H\tmp\userdata'

async def fill_passwords_if_necessary(page, password):
    await asyncio.sleep(random.uniform(1, 2))

    password_input_1 = page.locator('//html/body/div[1]/div[7]/div[6]/div[3]/div[1]/div[2]/form/div/div/div[3]/div[1]/input')
    password_input_2 = page.locator('//html/body/div[1]/div[7]/div[6]/div[3]/div[1]/div[2]/form/div/div/div[4]/div[1]/input')
    done_button = page.locator('//html/body/div[1]/div[7]/div[6]/div[3]/div[1]/div[2]/form/div/div/div[5]/div/button/span')

    if await password_input_1.count() > 0:
        await password_input_1.fill(password)
        if await password_input_2.count() > 0:
            await password_input_2.fill(password)
            await asyncio.sleep(random.uniform(1, 2))
            if await done_button.count() > 0:
                await done_button.click()
    else:
        print("Password input field not found.")


async def wait_for_hcaptcha_solution(page, css_selector = '.capsolver-solver-info', max_wait_time = 130, interval = 2):
    """
    Polls for the presence of the word 'solved' in the inner text of a specified element.

    Args:
        page (Page): Playwright Page instance.
        css_selector (str): CSS selector for the element to check.
        max_wait_time (int): Maximum time to wait for the solution, in seconds.
        interval (int): Interval between checks, in seconds.
    """
    try:
        # Polling loop to check the content of the element at intervals
        for _ in range(0, max_wait_time, interval):
            try:
                # Wait for the element to appear within the specified interval
                element = await page.wait_for_selector(css_selector, timeout=interval * 1000)
                
                # Get the inner text of the element
                content = await element.inner_text()
                
                # Check if the word 'solved' is in the content
                if 'solved' in content.lower():
                    print("Target element has reached the desired state: Captcha solved!")
                    return True
            except TimeoutError:
                # If element not found within interval, continue polling
                pass

        # Timeout reached without finding the target word
        print("Timeout: Desired state not reached within the specified time.")
        return False

    except Exception as e:
        print(f"An error occurred: {e}")
        return False
    


async def main():
    async with async_playwright() as p:
        # Launching Chromium with Brave executable and required arguments
        browser = await p.chromium.launch_persistent_context(
            user_data_dir=USER_DATA_DIRECTORY,
            executable_path=BRAVE_PATH,
            headless=False,
            args=[
                f"--user-agent={ua.chrome}",   # Setting a custom user agent
                f"--load-extension={EXTENSION_PATH}",   # Enabling extension
                "--no-sandbox",
                "--disable-blink-features=AutomationControlled",  # Hide automation flag
                "--disable-infobars",  # Removes Chrome's "Chrome is being controlled by automation" message
            ]
        )

        page = await browser.new_page()

        # Navigate to the Steam join page
        await page.goto("https://store.steampowered.com/join")

        wait_for_hcaptcha_solution(page)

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
        await page.fill('//html/body/div[1]/div[7]/div[6]/div[3]/div[1]/div[2]/form/div/div/div[2]/div/input', email_address, timeout=600000)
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

        await asyncio.sleep(random.uniform(4,6))

        fill_passwords_if_necessary(page, password)

        update_created_successfully(email_address, True)
        
        # Optional: Add a final wait to ensure form submission
        await asyncio.sleep(5)

        # Close browser
        await browser.close()

        #save to json here and launch new python subprocess


# Run the main function
asyncio.run(main())