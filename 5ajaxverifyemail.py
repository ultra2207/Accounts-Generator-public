import requests

cookies = {
    'browserid': '3740895556255615420',
    'timezoneOffset': '19800,0',
    'steamCountry': 'IN%7C10ac6b358a2afe5a29c7fcdc3e8e26fd',
    'sessionid': 'ed552f3a771731a325535b61',
}

headers = {
    'Accept': '*/*',
    'Accept-Language': 'en-US,en;q=0.8',
    'Connection': 'keep-alive',
    'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8',
    # 'Cookie': 'browserid=3740895556255615420; timezoneOffset=19800,0; steamCountry=IN%7C10ac6b358a2afe5a29c7fcdc3e8e26fd; sessionid=ed552f3a771731a325535b61',
    'Origin': 'https://store.steampowered.com',
    'Referer': 'https://store.steampowered.com/join',
    'Sec-Fetch-Dest': 'empty',
    'Sec-Fetch-Mode': 'cors',
    'Sec-Fetch-Site': 'same-origin',
    'Sec-GPC': '1',
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36',
    'X-Requested-With': 'XMLHttpRequest',
    'sec-ch-ua': '"Chromium";v="130", "Brave";v="130", "Not?A_Brand";v="99"',
    'sec-ch-ua-mobile': '?0',
    'sec-ch-ua-platform': '"Windows"',
}

data = {
    'email': 'idly-winner-corral@duck.com',
    'captchagid': '4611216195411484339',
    'captcha_text': 'P1_eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9.hadwYXNza2V5xQUNSZy8Rr_J9TQPNfyLdpyJ6Gko8A1sdSGpkRBQgg3tFKbosLz1VeV5A3ztySMH2OvmeDAzxramSxQxQIq9zeZ-zC7Z5ABSm3Zs4uhKdSp0o37xrJHnMOu0e6g9s8Lne9kHuqXonbo0M40uG-wpchBi44YxcNWBO-gwVerVVmawCmugql2snpkzvXxj_cpm_TpiQrF4OJ8XOXY9z8qiSYwLEgSPTx3l9KKgj3i1Fg8P3T-0dqUPY2ylUOEqV_nu1WIypYZ932ydhO_jUVc9efiZm7KneQ5Z-Td9s1KUcCHcdH1hrkuoPMOQDCaDmxPvDDht4X79NDadL7l4tfdRfPRTxgE244x-UpujJeF9j8EFxVyB3Csy7J1a_BaRDvI8y0RFjh2Ao40ElM7Fp_2mDD1cx3sgapN4iiCTk9TA3-WXdpaoju1WatFap7ME6u632edg8EUmUhBlQy53GY6h6EyzVmYy7GUm_jDfHK-L6PlUH5SL-5mmzVo3SiLaRUUPLrSduwn82sSvfv8ThUM8mD-PUQFvRWSFGJ1nG6JZItMPQESosi3eiYOBShmoDU2g5OXk-uR7CYZxx2w38biI6C8jd8PBLb0RQOLJH2ePMmTxbHdfS22lzlNVz0W3sVIWMN339MlhGomjSPJvxolzX9zqQ4RH8vS4cmE4VItxkmNE2vznVjS3VV5Qt130DWE4uAd8DnyDj56R8i9bi9j_2ZkmfDN7jDrap08dc_QLf7R21QLyjz4vctAqv9IG4HqMQZv7PbtNbhqCM7_orfgYgDsfti28VaTmil7psZdUwa5_83Ucxamva0ZNKeQf8LV1rUFhjC8NANlhi2nbUAS32SpJPVk-HfwfY_HoKqrynM2dpYXp4G9J716ZHY7I7ZouamZqsI-MVknN1yUSKuM-UDVmRp7aXhbS8vVS66I8e977V5vOrSckcLqlfG4-s2WxTWKLSsaHKdY8pZkJUkjEGV51_orf5lZYkm4jZUJIOcx_Gsomfx6i3oqe78oQTe0XQdXwB-ZBIfoJg7tjR0ybzSR8qQJfA7v0AHU1A8nIMG2bLbin5U3wD3IoIc8jNcxc8WzEEICwN3z7QxrLdhFbqagfHQC3FV-LLxBn9U9EdGMd23bCRbAnKEA0ZqVSyMZi07oVQIZzNyxVS1FJNudeuAsfEZTVD2kz-Vuz8yg_bK3SBP9374WQx5rwRdQAhfqGxLZy7gDEjvRGutmUFvirXY-kqHo_m7t4H9jeG8iP9XjzDfwUDpeH-N5cpZfIaOJm7K9w2vxLeEzZoy5EhXCZ_osI51yybfaQdkyal5D58rtRj--aNFeY8opbf_UaB6FYeguZ4b8zxLTfs9pBcfM3pi_2hKQ_mfpTS4UfAmU1vpQ2tg2lt91auxL2VquaxaaVVyUeB-Jgs8W0TMHDDcMGKfFZffrrpyfA_3nxlfqUhM6riLd06RNYv7ayI4sOtOj1PO3SxWDdf0V2JepuvZGJyV483_QQY0cku5-R88pDWNG8N45x4SGh89lgxQ7gDhhFkuMQ8xRFEwJ-MMC1vpT_UeRuysJoO-DU7YpSGgQAsK466QMZ4sYyXF5GJAdPIJtnXxBQ1koWh7kiuJp8xtAAbUTbe65jO3TqDSjRP6mpqLl15SZ0R0hS0zog2tGTO10qy0rD6Ib8PaUpGRlChRv0H0bqk0DxAjUWHItCurlQrbANi2j2RbpC7jo4rKAxdRnfo2V4cM5nJl_qqHNoYXJkX2lkzg9y6m-ia3KnNTM0NzkwM6JwZAA.43KSYam5vMInWPVd7f60IIH9jZbZYUvv7iTo1FckBMw',
    'elang': '0',
    'init_id': '8053462212118595168',
    'guest': 'false',
}

response = requests.post('https://store.steampowered.com/join/ajaxverifyemail', cookies=cookies, headers=headers, data=data)

# response looks like: {"success":1,"sessionid":"9717922436750784","details":""}