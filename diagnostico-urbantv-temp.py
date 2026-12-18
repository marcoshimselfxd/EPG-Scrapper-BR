import re, requests, time
from urllib.parse import urlencode

URL = 'https://guide.urbantv.com.br/dados/v1/canais.json'
BASE = 'https://guide.urbantv.com.br'
H = {'User-Agent': 'Mozilla/5.0'}

def decode_page(html):
    m = re.search(r"var Q=(\[[^\]]*\])", html)
    Q = eval(m.group(1))
    D = list(Q)
    def pi(s):
        mm = re.match(r'[-+]?\d+', s)
        return int(mm.group()) if mm else 0
    def Y(h):
        return D[h - 0xa2]
    for _ in range(1000):
        try:
            E = (-pi(Y(0xcb))/1 + pi(Y(0xbc))/2*(pi(Y(0xa6))/3) + pi(Y(0xda))/4*(pi(Y(0xbf))/5)
                 + -pi(Y(0xca))/6 + -pi(Y(0xc7))/7 + pi(Y(0xd0))/8*(pi(Y(0xb9))/9)
                 + -pi(Y(0xc2))/10*(pi(Y(0xaf))/11))
            if E == 0xe8a29:
                break
            D.append(D.pop(0))
        except Exception:
            D.append(D.pop(0))
    def z(h):
        return D[h - 0xa2]
    # mapping a0x
    mm = re.search(r"a0x=\{([^}]*)\}", html)
    amap = {}
    if mm:
        for k, v in re.findall(r"(\w+):(0x[0-9a-f]+)", mm.group(1)):
            amap[k] = int(v, 16)
    # action path and pdata and ts
    action = re.search(r"K='([^']+)'", html).group(1)
    pdata = re.search(r"d='([^']+)'", html).group(1)
    ts = re.search(r"'ts','(\d+)'", html).group(1)
    # id expression from form branch: O[z(a0x.W)]=z(a0x.H)+z(a0x.m)+z(0xa2)+'c7'
    expr = re.search(r"O\[z\(a0x\.W\)\]=([^,]+)", html).group(1)
    parts = []
    for piece in expr.split('+'):
        piece = piece.strip()
        if piece.startswith("'") and piece.endswith("'"):
            parts.append(piece[1:-1])
        else:
            mo = re.fullmatch(r"z\((0x[0-9a-f]+|a0x\.\w+)\)", piece)
            key = mo.group(1)
            idx = int(key, 16) if key.startswith('0x') else amap[key.replace('a0x.', '')]
            parts.append(z(idx))
    id_val = ''.join(parts)
    # wsidchk: as expressoes do site usam +[] para forcar concatenacao de
    # strings ("3"+"5"+...); o resultado e o numero gigante, nao a soma simples.
    def js_num(expr):
        groups = re.findall(r'\(([^()]*)\)', expr)
        vals = []
        for g in groups:
            tokens = re.findall(r'!\+\[\]|!!\[\]|\[\]', g)
            total = sum(1 for t in tokens if t in ('!+[]', '!![]'))
            is_str = any(t == '[]' for t in tokens)
            vals.append(str(total) if is_str else total)
        acc = vals[0]
        for v in vals[1:]:
            if isinstance(acc, str) or isinstance(v, str):
                acc = str(acc) + str(v)
            else:
                acc = acc + v
        return int(acc)
    u_m = re.search(r"u=\+\((\(.*?\))\),D=", html)
    w_m = re.search(r"w=\+\((\(.*?\))\),F=", html)
    wsid = None
    if u_m and w_m:
        wsid = js_num(u_m.group(1)) + js_num(w_m.group(1))
    return action, pdata, ts, id_val, wsid

s = requests.Session()
r = s.get(URL, timeout=20, headers=H)
ct = r.headers.get('content-type', '')
print('primeiro GET:', r.status_code, ct, len(r.content), flush=True)
if 'json' in ct:
    print('NAO BLOQUEADO', flush=True)
else:
    action, pdata, ts, id_val, wsid = decode_page(r.text)
    print('action=', action, 'pdata=', pdata, 'ts=', ts, 'id=', id_val, 'wsid=', wsid, flush=True)
    params = {'wsidchk': wsid, 'pdata': pdata, 'id': id_val, 'ts': ts, 'cttl': '0'}
    url = BASE + action + '?' + urlencode(params)
    print('submetendo:', url[:200], flush=True)
    r2 = s.get(url, timeout=20, headers={**H, 'Referer': URL})
    print('resposta desafio:', r2.status_code, r2.headers.get('content-type'), len(r2.content), 'cookies=', s.cookies.get_dict(), flush=True)
    print('corpo desafio:', r2.text[:400].replace('\n',' '), flush=True)
    time.sleep(2)
    r3 = s.get(URL, timeout=20, headers=H)
    print('segundo GET:', r3.status_code, r3.headers.get('content-type'), len(r3.content), flush=True)
    print('inicio:', r3.text[:200].replace('\n',' '), flush=True)
