import time, requests
URL = 'https://www.tvplus.com.br/categoria/esportes'
H = {'User-Agent': 'Mozilla/5.0'}
for i in range(1, 4):
    try:
        r = requests.get(URL, timeout=25, headers=H)
        print(f'tentativa {i}: HTTP {r.status_code} | {r.headers.get("content-type")} | {len(r.content)} bytes', flush=True)
        if r.status_code == 200 and 'div class="program"' in r.text:
            print('  contem div.program (ok)', flush=True)
        break
    except Exception as e:
        print(f'tentativa {i}: ERRO {type(e).__name__}: {str(e)[:150]}', flush=True)
        time.sleep(5)
try:
    from curl_cffi import requests as cr
    r = cr.get(URL, timeout=25, impersonate='chrome')
    print(f'curl_cffi: HTTP {r.status_code} | {r.headers.get("content-type")} | {len(r.content)} bytes', flush=True)
except Exception as e:
    print(f'curl_cffi ERRO {type(e).__name__}: {str(e)[:150]}', flush=True)
