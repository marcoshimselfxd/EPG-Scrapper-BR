import traceback
from urllib.parse import urlencode
from Scrapers import scraper_urbantv as m
URL = m.BASE + '/canais.json'
try:
    r = m.SESSAO.get(URL, timeout=20, headers=m.CABECALHOS)
    ct = r.headers.get('content-type', '')
    print('initial:', r.status_code, ct, len(r.content), flush=True)
    if r.status_code != 200:
        print('STATUS', r.status_code, 'BODY:', r.text[:500].replace('\n',' '), flush=True)
    if 'json' in ct and r.status_code == 200:
        print('NAO BLOQUEADO', flush=True)
    else:
        print('title head:', r.text[:300].replace('\n', ' '), flush=True)
        try:
            action, pdata, ts, id_val, wsid = m._decodificar_desafio(r.text)
            print('decoded:', action, pdata, ts, id_val, wsid, flush=True)
            params = {'wsidchk': wsid, 'pdata': pdata, 'id': id_val, 'ts': ts, 'cttl': '0'}
            url_desafio = m.ORIGEM + action + '?' + urlencode(params)
            r2 = m.SESSAO.get(url_desafio, timeout=20, headers={**m.CABECALHOS, 'Referer': URL})
            print('challenge:', r2.status_code, r2.headers.get('content-type'), len(r2.content), flush=True)
            print('challenge body:', r2.text[:1000].replace('\n', ' '), flush=True)
            print('cookies:', m.SESSAO.cookies.get_dict(), flush=True)
            r3 = m.SESSAO.get(URL, timeout=20, headers=m.CABECALHOS)
            print('retry:', r3.status_code, r3.headers.get('content-type'), len(r3.content), flush=True)
            print('retry body:', r3.text[:300].replace('\n', ' '), flush=True)
        except Exception:
            traceback.print_exc()
except Exception:
    traceback.print_exc()
