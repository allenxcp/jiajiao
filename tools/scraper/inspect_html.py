import requests
from bs4 import BeautifulSoup

url = 'https://www.willhumanedu.com/teacher_library.html'
headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
}
resp = requests.get(url, headers=headers, timeout=30)
resp.encoding = resp.apparent_encoding
print('status', resp.status_code)
print('len', len(resp.text))
with open('teacher_library.html', 'w', encoding='utf-8') as f:
    f.write(resp.text)

soup = BeautifulSoup(resp.text, 'html.parser')
# 先打印一些常见容器标签
for tag in ['.teacher-item', '.teacher', '.item', '.list-item', '.teacher-card', '.card', '.col-md', '.col-sm']:
    elems = soup.select(tag)
    if elems:
        print(f'{tag}: {len(elems)}')
        print(elems[0].prettify()[:1200])
        break
