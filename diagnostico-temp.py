import requests, re
from bs4 import BeautifulSoup
CATS = [
 'https://www.guiadetv.com/categorias/variedades.html',
 'https://www.guiadetv.com/categorias/tv-aberta.html',
 'https://www.guiadetv.com/categorias/noticias.html',
 'https://www.guiadetv.com/categorias/infantil.html',
 'https://www.guiadetv.com/categorias/filmes-e-series.html',
 'https://www.guiadetv.com/categorias/esportes.html',
 'https://www.guiadetv.com/categorias/documentarios.html',
]
for u in CATS:
    try:
        r = requests.get(u, timeout=15, headers={'User-Agent': 'Mozilla/5.0'})
        soup = BeautifulSoup(r.content, 'html.parser')
        n = len(soup.find_all('a', href=re.compile(r'/canal/')))
        print(f"{r.status_code} | {n:3d} links | {len(r.content):6d} bytes | {u.split('/')[-1]}", flush=True)
    except Exception as e:
        print(f"ERRO {type(e).__name__}: {str(e)[:120]} | {u.split('/')[-1]}", flush=True)
