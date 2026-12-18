import requests
URL = 'https://guide.urbantv.com.br/dados/v1/canais.json'
def show(nome, r):
    print(f'== {nome}: HTTP {r.status_code} | {r.headers.get("content-type")} | {len(r.content)} bytes', flush=True)
    for k in ('server', 'cf-mitigated', 'cf-ray', 'retry-after', 'x-cache', 'via'):
        if k in r.headers: print('   header', k, '=', r.headers[k], flush=True)
    print('   corpo:', r.text[:900].replace('\n', ' '), flush=True)
try:
    r = requests.get(URL, timeout=20, headers={'User-Agent': 'Mozilla/5.0'})
    show('requests UA simples', r)
except Exception as e:
    print('requests simples erro:', type(e).__name__, str(e)[:200], flush=True)
try:
    r = requests.get(URL, timeout=20, headers={
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
        'Accept': 'application/json, text/plain, */*', 'Accept-Language': 'pt-BR,pt;q=0.9',
        'Referer': 'https://guide.urbantv.com.br/'})
    show('requests browser', r)
except Exception as e:
    print('requests browser erro:', type(e).__name__, str(e)[:200], flush=True)
try:
    from curl_cffi import requests as cr
    r = cr.get(URL, timeout=20, impersonate='chrome')
    show('curl_cffi chrome', r)
except Exception as e:
    print('curl_cffi erro:', type(e).__name__, str(e)[:200], flush=True)
