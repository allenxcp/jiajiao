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
    'sign': 'asadasd',
    'do': 'GetJyInfo',
    'cityname': '北京市',
    'id': '32692',
    'appid': 'wxed76476f500d1f7c',
    'timestamp': timestamp,
    'nostr': nostr,
}
resp = requests.post(url, data=form, timeout=30)
print('status', resp.status_code)
print(resp.text[:3000])
