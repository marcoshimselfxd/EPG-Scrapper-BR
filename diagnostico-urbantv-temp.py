import time, requests
URL = 'https://guide.urbantv.com.br/dados/v1/canais.json'
H = {'User-Agent': 'Mozilla/5.0'}

def desc(r):
    ct = r.headers.get('content-type', '')
    ok = 'json' in ct
    print(f'HTTP {r.status_code} | {ct} | {len(r.content)} bytes | json={ok}', flush=True)
    if not ok:
        print('  headers:', {k: v for k, v in r.headers.items() if k.lower() in ('server','set-cookie','cf-ray','cf-mitigated','retry-after','x-powered-by')}, flush=True)
        print('  corpo:', r.text[:2500].replace('\n', ' '), flush=True)

s = requests.Session()
for i in range(1, 5):
    try:
        r = s.get(URL, timeout=20, headers=H)
        print(f'-- tentativa {i} (mesma sessão): ', end='', flush=True)
        desc(r)
        if 'json' in r.headers.get('content-type', ''):
            print('PASSOU na tentativa', i, flush=True)
            break
    except Exception as e:
        print(f'-- tentativa {i}: ERRO {type(e).__name__}: {str(e)[:150]}', flush=True)
    time.sleep(7)

print('-- sessão nova depois de 15s --', flush=True)
time.sleep(15)
try:
    r = requests.get(URL, timeout=20, headers=H)
    desc(r)
except Exception as e:
    print('ERRO:', type(e).__name__, str(e)[:150], flush=True)
