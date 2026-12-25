import traceback
from urllib.parse import urlencode
import requests
from curl_cffi import requests as cr
from Scrapers import scraper_urbantv as m

URL = m.BASE + '/canais.json'
r = requests.get(URL, timeout=20, headers=m.CABECALHOS)
print('requests:', r.status_code, r.headers.get('content-type'), len(r.content), flush=True)
c = cr.Session()
rc = c.get(URL, timeout=20, impersonate='chrome')
print('curl_cffi session:', rc.status_code, rc.headers.get('content-type'), len(rc.content), flush=True)
if 'json' in rc.headers.get('content-type','') and rc.status_code == 200:
    print('CURL_CFFI PASSOU', flush=True)
elif 'wsidchk' in rc.text or 'One moment' in rc.text:
    print('challenge via curl_cffi session, resolvendo...', flush=True)
    try:
        action, pdata, ts, id_val, wsid = m._decodificar_desafio(rc.text)
        print('decoded:', action, pdata, ts, id_val, wsid, flush=True)
        params = {'wsidchk': wsid, 'pdata': pdata, 'id': id_val, 'ts': ts, 'cttl': '0'}
        url_desafio = m.ORIGEM + action + '?' + urlencode(params)
        r2 = c.get(url_desafio, timeout=20, impersonate='chrome', headers={'Referer': URL})
        print('challenge resp:', r2.status_code, r2.headers.get('content-type'), len(r2.content), r2.text[:300].replace('\n',' '), flush=True)
        print('cookies:', c.cookies.get_dict(), flush=True)
        r3 = c.get(URL, timeout=20, impersonate='chrome')
        print('retry:', r3.status_code, r3.headers.get('content-type'), len(r3.content), r3.text[:200].replace('\n',' '), flush=True)
    except Exception:
        traceback.print_exc()
