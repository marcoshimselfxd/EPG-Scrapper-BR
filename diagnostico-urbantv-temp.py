import traceback
from urllib.parse import urlencode
import requests
from curl_cffi import requests as cr
from Scrapers import scraper_urbantv as m

URL = m.BASE + '/canais.json'
r = requests.get(URL, timeout=20, headers=m.CABECALHOS)
ct = r.headers.get('content-type', '')
print('requests:', r.status_code, ct, len(r.content), r.text[:160].replace('\n',' '), flush=True)
rc = cr.get(URL, timeout=20, impersonate='chrome')
ctc = rc.headers.get('content-type', '')
print('curl_cffi:', rc.status_code, ctc, len(rc.content), rc.text[:160].replace('\n',' '), flush=True)
if 'json' in ctc and rc.status_code == 200:
    print('CURL_CFFI PASSOU', flush=True)
elif 'wsidchk' in rc.text or 'One moment' in rc.text:
    print('challenge via curl_cffi, tentando resolver...', flush=True)
    try:
        action, pdata, ts, id_val, wsid = m._decodificar_desafio(rc.text)
        print('decoded:', action, pdata, ts, id_val, wsid, flush=True)
        params = {'wsidchk': wsid, 'pdata': pdata, 'id': id_val, 'ts': ts, 'cttl': '0'}
        url_desafio = m.ORIGEM + action + '?' + urlencode(params)
        s = requests.Session()
        r2 = s.get(url_desafio, timeout=20, headers={**m.CABECALHOS, 'Referer': URL})
        print('challenge via requests session:', r2.status_code, r2.headers.get('content-type'), len(r2.content), r2.text[:200].replace('\n',' '), flush=True)
        print('cookies:', s.cookies.get_dict(), flush=True)
        r3 = s.get(URL, timeout=20, headers=m.CABECALHOS)
        print('retry requests session:', r3.status_code, r3.headers.get('content-type'), len(r3.content), flush=True)
    except Exception:
        traceback.print_exc()
