import time, requests
URL = 'https://guide.urbantv.com.br/dados/v1/canais.json'
H = {'User-Agent': 'Mozilla/5.0'}
ruins = 0
for i in range(20):
    try:
        r = requests.get(URL, timeout=20, headers=H)
        ct = r.headers.get('content-type', '')
        if 'json' in ct:
            print(f'{i}: HTTP {r.status_code} json ok', flush=True)
        else:
            ruins += 1
            print(f'{i}: HTTP {r.status_code} | {ct} | {len(r.content)} bytes | server={r.headers.get("server")}', flush=True)
            print('   corpo:', r.text[:500].replace('\n', ' '), flush=True)
            if ruins >= 2:
                break
    except Exception as e:
        ruins += 1
        print(f'{i}: ERRO {type(e).__name__}: {str(e)[:150]}', flush=True)
        if ruins >= 2:
            break
    time.sleep(1)
print('total ruins:', ruins, flush=True)
try:
    from curl_cffi import requests as cr
    r = cr.get(URL, timeout=20, impersonate='chrome')
    print('curl_cffi chrome:', r.status_code, r.headers.get('content-type'), len(r.content), flush=True)
except Exception as e:
    print('curl_cffi erro:', type(e).__name__, str(e)[:150], flush=True)
