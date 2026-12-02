import requests
UA = 'Mozilla/5.0'
r = requests.get('https://www.guiadetv.com/categorias/variedades.html', timeout=15, headers={'User-Agent': UA})
print("status:", r.status_code, "| bytes:", len(r.content))
print("---- corpo (500) ----")
print(r.text[:500].replace('\n', ' '))
print("---- headers relevantes ----")
for k in ('server', 'cf-mitigated', 'cf-ray', 'content-type'):
    if k in r.headers:
        print(k, '=', r.headers[k])
