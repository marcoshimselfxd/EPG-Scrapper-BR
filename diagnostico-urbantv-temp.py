import requests
URL = 'https://guide.urbantv.com.br/dados/v1/canais.json'
r = requests.get(URL, timeout=20, headers={'User-Agent': 'Mozilla/5.0'})
ct = r.headers.get('content-type', '')
print('HTTP', r.status_code, '|', ct, '|', len(r.content), flush=True)
if 'json' not in ct:
    print('=== INICIO DO CORPO ===', flush=True)
    print(r.text, flush=True)
    print('=== FIM DO CORPO ===', flush=True)
else:
    print('json ok', flush=True)
