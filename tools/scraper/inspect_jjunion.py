import requests
url = 'https://www.jjunionedu.com/teacher/32692'
headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
resp = requests.get(url, headers=headers, timeout=30)
resp.encoding = resp.apparent_encoding
print('status', resp.status_code)
with open('teacher_32692.html', 'w', encoding='utf-8') as f:
    f.write(resp.text)
print('saved', len(resp.text))
