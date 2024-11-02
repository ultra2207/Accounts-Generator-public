import requests

headers = {
    'accept': 'application/json',
    'accept-language': 'en-US,en;q=0.8',
    # 'content-length': '0',
    'content-type': 'text/plain',
    'origin': 'https://newassets.hcaptcha.com',
    'priority': 'u=1, i',
    'referer': 'https://newassets.hcaptcha.com/',
    'sec-ch-ua': '"Chromium";v="130", "Brave";v="130", "Not?A_Brand";v="99"',
    'sec-ch-ua-mobile': '?0',
    'sec-ch-ua-platform': '"Windows"',
    'sec-fetch-dest': 'empty',
    'sec-fetch-mode': 'cors',
    'sec-fetch-site': 'same-site',
    'sec-gpc': '1',
    'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36',
}

params = {
    'v': '05c78a4',
    'host': 'store.steampowered.com',
    'sitekey': '8cf23430-f9c8-4aaa-9ba2-da32f65adf2e',
    'sc': '1',
    'swa': '1',
    'spst': '0',
}

response = requests.post('https://api.hcaptcha.com/checksiteconfig', params=params, headers=headers)

"""
reponse looks like:
{
    "features": {
        "custom_theme": true,
        "enc_get_req": true
    },
    "c": {
        "type": "hsw",
        "req": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9.eyJmIjowLCJzIjoyLCJ0IjoidyIsImQiOiI1YUd6L3NaaHhtM256ZnMyOHRheUE0K1VCT3ZOdFRNNnNpTVBUYVFrQlVsbng5UHJGeHlLSG14OUhiWkV6UmhtUWtjaTdOeHc2TlhrYmI5SWM0SmF2WG1YSTJURmsveDBmaHpQc2tBUXEvQzJLTnJpQWJkblhLZFk3cnF6bElVR0FHSHdkWXJGV3ZLWXA3blFtSUJYKzBPN0NUNUJCRm80eExmeG9WT09jODFlQTlLTnhGaFhCUG5sN0ZNMFRKcEh5dlFtcUxHc0xXRHBJUVl1Y3VIZDRtZ3djeXYzcEdDUWNMQ2xOeis5RlJyZTIyVG5qQkhLK0pBMStKVG56QT09SWNLOTYvcmxTYTIxdUxWaSIsImwiOiIvYy8wZDY5ZDFhMzU5MTE5YmQwZTJjNWNhN2YxMWYzMDBhYzA1MDUxN2ZkMTliNjEyZjg2YzBjNzVhMmIwYjM5Y2JlIiwiaSI6InNoYTI1Ni0yVERZY2QwL1FCdENSanJxV1hFVXJOTENnWVFEVlgyNkpNc0IrTUpXbG9rPSIsImUiOjE3MzA1NjgzMDksIm4iOiJoc3ciLCJjIjoxMDAwfQ.kWZdnokMofDJpyzM3E_qZVxQ6D62HSmLuDyaRmQNp20"
    },
    "pass": true
}

"""