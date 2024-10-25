import asyncio
from playwright.async_api import async_playwright
from datetime import datetime
from faker import Faker
import random

def get_random_name():
    fake = Faker()
    base_name = fake.user_name()
    random_numbers = ''.join(str(random.randint(0,9)) for _ in range(4))
    return f"{base_name}{random_numbers}"

ALIASES_PER_CYCLE = 35
NUM_CYCLES = 3
CYCLE_SLEEP = 1  # seconds
BETWEEN_CYCLES_SLEEP = 620  # seconds

# Define the cookies
cookies = [
    {
        "name": "Features",
        "value": "MailHomePageJuly24:A, TestExperiment:Vari",
        "domain": ".proton.me",
        "path": "/",
        "expires": int(datetime(2025, 1, 23, 15, 21, 33).timestamp()),
        "httpOnly": False,
        "secure": True,
        "sameSite": "Lax"
    },
    {
        "name": "Session-Id",
        "value": "Zw6per5-kGhfF03PtAdSFgAAB8A",
        "domain": ".proton.me",
        "path": "/",
        "expires": int(datetime(2025, 11, 25, 3, 47, 22).timestamp()),
        "httpOnly": False,
        "secure": True,
        "sameSite": "Lax"
    },
    {
        "name": "Tag",
        "value": "default",
        "domain": "pass.proton.me",
        "path": "/",
        "expires": int(datetime(2025, 1, 23, 15, 21, 32).timestamp()),
        "httpOnly": False,
        "secure": True,
        "sameSite": "Lax"
    },
    {
        "name": "zlcmid",
        "value": "1OFn61dZ8mnNNqE",
        "domain": ".proton.me",
        "path": "/",
        "expires": int(datetime(2024, 12, 31, 18, 29, 59).timestamp()),
        "httpOnly": False,
        "secure": True,
        "sameSite": "Lax"
    },
    {
        "name": "no-offer",
        "value": "1",
        "domain": "pass.proton.me",
        "path": "/",
        "expires": int(datetime(2025, 10, 19, 15, 53, 49).timestamp()),
        "httpOnly": False,
        "secure": True,
        "sameSite": "Lax"
    },
    {
        "name": "Domain",
        "value": "15",
        "domain": "proton.me",
        "path": "/",
        "expires": int(datetime(2025, 1, 23, 15, 21, 33).timestamp()),
        "httpOnly": False,
        "secure": True,
        "sameSite": "None"
    }
]

async def create_aliases_cycle(page):
    for _ in range(ALIASES_PER_CYCLE):
        # Click on the button with the specified XPath
        await page.click('//html/body/div[1]/div[2]/div[2]/main/div/header/div/button[2]')
        await page.wait_for_load_state("networkidle")

        # Click on the subsequent button
        await page.click('//html/body/div[4]/div[2]/ul/li[2]/button/div')
        await page.wait_for_load_state("networkidle")

        # Type a random believable name into the input field
        random_name = get_random_name()
        await page.fill('//html/body/div[4]/dialog/div/div/article/div[2]/div/div[3]/div/div/form/fieldset[1]/div/div/div/div[1]/div/div/input', random_name)
        await page.wait_for_load_state("networkidle")

        # Close the dialog by clicking on the specified button
        await page.click('//html/body/div[4]/dialog/div/div/article/div[1]/header/div/div/button')
        await page.wait_for_load_state("networkidle")

        await asyncio.sleep(CYCLE_SLEEP)

async def load_with_cookies_and_automate():
    async with async_playwright() as p:
        # Set up Chrome executable path
        chrome_path = "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe"

        # Launch the browser with the path to Chrome
        browser = await p.chromium.launch_persistent_context(
            user_data_dir="/tmp/playwright",  # Directory to store user data
            executable_path=chrome_path,
            headless=False
        )

        # Add cookies to the browser context
        await browser.add_cookies(cookies)

        # Open a new page and go to the specified URL
        page = await browser.new_page()
        await page.goto("https://pass.proton.me/u/0/", wait_until="networkidle")

        # Step 1: Enter the password in the first input field
        await page.fill('//html/body/div[1]/div[4]/div/main/div/div[2]/form/div[1]/div[1]/div/div[1]/input', 'Riya@1588789')
        await page.wait_for_load_state("networkidle")

        # Step 2: Click the submit button
        await page.click('//html/body/div[1]/div[4]/div/main/div/div[2]/form/button')
        await page.wait_for_load_state("networkidle")

        # Step 3: Click the next button
        await page.click('//html/body/div[1]/div[2]/div[2]/div/div[3]/div/div[1]/div[3]/div/div/div[3]/button/div/div[1]/div/span')
        await page.wait_for_load_state("networkidle")

        # Run the specified number of cycles
        for cycle in range(NUM_CYCLES):
            print(f"Starting cycle {cycle + 1}")
            await create_aliases_cycle(page)
            if cycle < NUM_CYCLES - 1:  # Don't sleep after the last cycle
                print(f"Sleeping for {BETWEEN_CYCLES_SLEEP} seconds")
                await asyncio.sleep(BETWEEN_CYCLES_SLEEP)

        # Close the browser
        await browser.close()

# Run the script
asyncio.run(load_with_cookies_and_automate())