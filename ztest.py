import asyncio
from playwright.async_api import async_playwright, TimeoutError

# Define the path to Mullvad's executable and the custom profile directory
MULLVAD_BROWSER_PATH = r"C:\Users\tempS\AppData\Local\Mullvad\MullvadBrowser\Release\mullvadbrowser.exe"
USER_DATA_DIRECTORY = r'C:\Users\tempS\AppData\Roaming\Mullvad\MullvadBrowser\Profiles\hi3hspww.MullvadPlaywrightProfile'

async def main():
    async with async_playwright() as p:
        # Launch Mullvad in a persistent context using the custom profile with the extension installed
        browser = await p.firefox.launch_persistent_context(
            user_data_dir=USER_DATA_DIRECTORY,
            executable_path=MULLVAD_BROWSER_PATH,
            headless=False,
            args=['--no-sandbox'],  # Try adding this
            timeout=30000, 
        )
        
        page = await browser.new_page()
        
        # Go to the target page
        await page.goto('https://accounts.hcaptcha.com/demo')
        
        # CSS selector and target content
        css_selector = '.capsolver-solver-info'
        target_text = 'Captcha solved!'
        max_wait_time = 150  # Total wait time in seconds
        interval = 2  # Check every 2 seconds
        
        try:
            # Polling loop to check the content of the element at intervals
            for _ in range(0, max_wait_time, interval):
                try:
                    element = await page.wait_for_selector(css_selector, timeout=interval * 1000)
                    content = await element.inner_text()
                    
                    if content == target_text:
                        print("Target element has reached the desired state: Captcha solved!")
                        break
                except TimeoutError:
                    pass
            else:
                print("Timeout: Desired state not reached within the specified time.")

        finally:
            await browser.close()

# Run the main function
asyncio.run(main())