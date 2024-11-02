import requests

cookies = {
    'browserid': '3740895556255615420',
    'timezoneOffset': '19800,0',
    'steamCountry': 'IN%7C10ac6b358a2afe5a29c7fcdc3e8e26fd',
    'sessionid': 'ed552f3a771731a325535b61',
}

headers = {
    'Accept': 'text/javascript, text/html, application/xml, text/xml, */*',
    'Accept-Language': 'en-US,en;q=0.8',
    'Connection': 'keep-alive',
    'Content-type': 'application/x-www-form-urlencoded; charset=UTF-8',
    # 'Cookie': 'browserid=3740895556255615420; timezoneOffset=19800,0; steamCountry=IN%7C10ac6b358a2afe5a29c7fcdc3e8e26fd; sessionid=ed552f3a771731a325535b61',
    'Origin': 'https://store.steampowered.com',
    'Referer': 'https://store.steampowered.com/join/completesignup?creationid=9717922436750784',
    'Sec-Fetch-Dest': 'empty',
    'Sec-Fetch-Mode': 'cors',
    'Sec-Fetch-Site': 'same-origin',
    'Sec-GPC': '1',
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36',
    'X-Prototype-Version': '1.7',
    'X-Requested-With': 'XMLHttpRequest',
    'sec-ch-ua': '"Chromium";v="130", "Brave";v="130", "Not?A_Brand";v="99"',
    'sec-ch-ua-mobile': '?0',
    'sec-ch-ua-platform': '"Windows"',
}

data = {
    'accountname': 'idly-winner-corral',
    'count': '1',
    'creationid': '9717922436750784',
}

response = requests.post('https://store.steampowered.com/join/checkavail/', cookies=cookies, headers=headers, data=data)

# response looks like {"bAvailable":true,"rgSuggestions":[]}