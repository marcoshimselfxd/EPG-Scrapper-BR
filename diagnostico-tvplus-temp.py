import requests
from bs4 import BeautifulSoup
import re
URL = 'https://www.tvplus.com.br/categoria/esportes'
H = {'User-Agent': 'Mozilla/5.0'}
try:
    r = requests.get(URL, timeout=25, headers=H)
    ct = r.headers.get('content-type', '')
    print('HTTP', r.status_code, '|', ct, '|', len(r.content), 'bytes', flush=True)
    print('server=', r.headers.get('server'), 'cf-ray=', r.headers.get('cf-ray'), flush=True)
    s = BeautifulSoup(r.content, 'html.parser')
    print('title:', s.title.get_text()[:80] if s.title else None, flush=True)
    print('div.program:', len(s.find_all('div', class_='program')), flush=True)
    links = s.find_all('a', href=re.compile(r'/programacao/'))
    print('links /programacao/:', len(links), flush=True)
    for a in links[:5]:
        print('  ', a.get('href'), '|', a.get_text().strip()[:40], flush=True)
    if 'json' not in ct and len(s.find_all('div', class_='program')) == 0:
        print('corpo:', r.text[:600].replace('\n', ' '), flush=True)
except Exception as e:
    print('ERRO', type(e).__name__, str(e)[:200], flush=True)
# testa um canal
try:
    r = requests.get('https://www.tvplus.com.br/programacao/sportv3', timeout=25, headers=H)
    print('canal HTTP', r.status_code, '|', r.headers.get('content-type'), '|', len(r.content), flush=True)
    s = BeautifulSoup(r.content, 'html.parser')
    print('canal div.program:', len(s.find_all('div', class_='program')), flush=True)
except Exception as e:
    print('canal ERRO', type(e).__name__, str(e)[:200], flush=True)
