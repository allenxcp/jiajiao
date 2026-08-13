import requests
import random
import time

url = 'https://wlrl.jjunionedu.com/app/index.php'
timestamp = str(int(time.time() * 1000))
nostr = str(random.randint(100, 999))
form = {
    'i': '2',
    'v': '1.0',
    'from': 'website',
    'c': 'entry',
    'a': 'website',
    'm': 'zh_tcwq',
    'sign': '196dc9fc9966ac8e9a654bd7dcd38c75',
    'do': 'GetJyList',
    'type': '2',
    'cityname': '北京市',
    'page': '1',
    'pagesize': '9',
    'timestamp': timestamp,
    'nostr': nostr,
}
resp = requests.post(url, data=form, timeout=30)
print('status', resp.status_code)
print(resp.text[:2000])
