import random
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from tqdm import tqdm
from bs4 import BeautifulSoup
from zutils import (
    get_new_session_and_proxy, get_headers, generate_random_account_name,
    generate_random_password, get_headers_ap,
    check_account_name_availability, check_password_availability, load_config
)
from zemailutils import pop_verify_email_url
import capsolver
from fake_useragent import UserAgent
from zdatabaseutils import (
    update_email_used_status,
    get_oldest_unused_email, check_database, create_steam_account_database,
    update_email_verification_status, update_emails_database,
)
from zsetamguard import add_steamguard, format_proxy_for_steamguard


def create_account_thread(use_proxy=True, retries=3):
    main_retry_count = 0
    email_count = check_database()
    if not email_count:
        update_emails_database()

    email_json = get_oldest_unused_email()
    if email_json:
            email_address = email_json["email_id"]
            refresh_token = email_json["refresh_token"]
            client_id = email_json["client_id"]
    
    while main_retry_count < retries:
        ua = UserAgent()
        useragent = ua.random
        
        try:           
            session, proxy_url = get_new_session_and_proxy()
            steamguard_formatted_proxy = format_proxy_for_steamguard(proxy_url)

            headers = get_headers(useragent)
            url = "https://store.steampowered.com/join/"
            params = {
                "": "",
                "snr": "1_60_4__62"
            }
            data = {
                "count": "1"
            }
            max_retries = 3
            retry_count = 0
            init_id = None
            while retry_count < max_retries:
                try:
                    response = session.get(url, headers=headers, params=params, data=data)
                    soup = BeautifulSoup(response.content, "html.parser")
                    init_id = soup.find("input", {"id": "init_id"})["value"]
                    break
                except Exception:
                    print("Failed to open login page:")
                    retry_count += 1
                    if retry_count < max_retries:
                        session, proxy_url = get_new_session_and_proxy()
                        steamguard_formatted_proxy = format_proxy_for_steamguard(proxy_url)
                        print("Switching IP and retrying")
                    else:
                        raise Exception("Get init_id failed.")
            cookies = response.cookies.get_dict()
            cookie_str = '; '.join([f"{k}={v}" for k, v in cookies.items()])
            print(cookie_str)
            headers = get_headers(useragent, cookie_str)
            url = "https://store.steampowered.com/join/refreshcaptcha/"

            data = {
                "hcaptcha": "1",
                "count": "1"
            }
            response = session.post(url, headers=headers, data=data)
            response_json = response.json()
            print(f'Refresh Captcha Response: {response_json}')
            gid = response_json['gid']
            gRecaptchaResponse = get_gRecaptchaResponse()
            print(f'gRecaptchaResponse: {gRecaptchaResponse}')
            if gRecaptchaResponse:
                headers = get_headers(useragent, cookie_str)
                url = "https://store.steampowered.com/join/ajaxverifyemail"
                data = {
                    "email": email_address,
                    "captchagid": gid,
                    "captcha_text": gRecaptchaResponse,
                    "elang": '0',
                    "init_id": init_id,
                    "guest": "false"
                }
                response = session.post(url, headers=headers, data=data)

                # here email_address is used check
                if response.json()['success'] == 1:
                    sessionid = response.json()['sessionid']
                    print(sessionid)
                    update_email_used_status(email_address, True)
                    ajax_retry_count = 0
                    while ajax_retry_count < retries:
                        try:
                            ajax_check_email_verified(sessionid, cookie_str, session, useragent, email_address, refresh_token, client_id, steamguardproxy=steamguard_formatted_proxy)
                            break
                        except Exception as e:
                            print(f'Error during ajax process: {str(e)}')
                            time.sleep(5)
                            ajax_retry_count += 1
                else:
                    print(response.text)
                    raise Exception("Captcha verification failed")
                print(response.text)
                session.close()

                break
            else:
                raise Exception("Captcha verification timed out")
        except Exception as e:
            print(f"Error in main: {str(e)}")
            main_retry_count += 1
            if main_retry_count >= retries:
                session.close()


def get_gRecaptchaResponse():
    solution = capsolver.solve(
    {
        "type": "HCaptchaTaskProxyLess",
        "websiteURL": "https://store.steampowered.com/join/",
        "websiteKey": "e18a349a-46c2-46a0-87a8-74be79345c92",
    }
    )
    return solution['gRecaptchaResponse']


def ajax_check_email_verified(g_creationSessionID, cookie_str, session, useragent, email_address, refresh_token, client_id, steamguardproxy):
    if not g_creationSessionID:
        return

    data = {'creationid': g_creationSessionID}
    url = 'https://store.steampowered.com/' + 'join/ajaxcheckemailverified'
    ap_headers = get_headers_ap(useragent, cookie_str)
    start_time = time.time()
    verified = False
    while True:
        # {
        #     "success": 36,
        # }
        if time.time() - start_time > 180:  # Exit loop after 3 minutes
            break
        response = session.post(url, data=data, headers=ap_headers)
        if response.ok:
            success = response.json()
            if success['success'] == 1 or verified:
                update_email_verification_status(email_address, True)
                account_name = generate_random_account_name()
                result = check_account_name_availability(account_name, g_creationSessionID, ap_headers, session)
                if result:
                    if result['bAvailable']:
                        print("Account name available:", account_name)
                    else:
                        print("Account name unavailable")
                        if 'rgSuggestions' in result and result['rgSuggestions']:
                            print("Suggested account names:", result['rgSuggestions'])
                            account_name = result['rgSuggestions'][0]
                else:
                    print("Unable to retrieve account name availability result")
                while True:
                    password = generate_random_password(random.randint(8, 12))

                    # Check password availability
                    password_result = check_password_availability(account_name, password, ap_headers, session)
                    if password_result:
                        if password_result['bAvailable']:
                            print("Password available:", password)
                            break  # Exit loop if password is available
                        else:
                            print("Password unavailable, generating a new password")
                create_steam_account(account_name, password, 1, g_creationSessionID, 0, False, cookie_str, session, email_address, useragent, refresh_token, client_id, steamguardproxy)
                break
            else:
                print('Waiting for email verification')
                if pop_verify_email_url(email_address, refresh_token, client_id, session, g_creationSessionID, useragent): # switch this to refresh token
                    time.sleep(5)
                    verified = True
                time.sleep(2)
        else:
            time.sleep(5)




def create_steam_account(accountname, pass_word, lt, g_creationSessionID, g_embeddedAppID, g_bGuest, cookie_str, session, email_address, useragent, refresh_token, client_id, steamguardproxy):
    iAjaxCalls = 0  # Simulating ++iAjaxCalls
    ap_headers = get_headers_ap(useragent, cookie_str)
    data = {
        'accountname': accountname,
        'password': pass_word,
        'count': iAjaxCalls,
        'lt': lt,
        'creation_sessionid': g_creationSessionID,
        'embedded_appid': g_embeddedAppID,
        'guest': g_bGuest
    }

    url = 'https://store.steampowered.com/' + 'join/createaccount/'
    max_retries = 10
    delay = 10  # Starting delay in seconds

    for attempt in range(max_retries):
        try:
            response = session.post(url, data=data, headers=ap_headers)
            if response.ok:
                result = response.json()
                create_steam_account_database(email_address, pass_word, accountname)
                add_steamguard(email_address, refresh_token, client_id, steamguardproxy)
                print('Account created successfully.')
                return result
            else:
                print(f'Attempt {attempt + 1}: Failed with status code {response.status_code}. Retrying in {delay} seconds...')
        
        except Exception as e:
            print(f'Attempt {attempt + 1}: An error occurred: {str(e)}. Retrying in {delay} seconds...')
        
        # Wait before next retry and double the delay
        time.sleep(delay)
        delay *= 2

    print('Failed to create account after multiple attempts.')
    return None


def main():
    config = load_config()

    # Retrieve executor number and API key
    executor_num = config["executor_num"]
    capsolver.api_key = config["capsolver_api_key"]
    
    executor = ThreadPoolExecutor(max_workers=executor_num)

    def task():
        create_account_thread()

    futures = [executor.submit(task) for _ in range(executor_num)]
    
    with tqdm(total=executor_num) as pbar:
        for future in as_completed(futures):
            future.result()  # This will raise exceptions if any task failed
            pbar.update(1)

    executor.shutdown()
    print("All tasks completed.")

if __name__ == "__main__":
    main()
