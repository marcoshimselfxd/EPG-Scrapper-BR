import traceback
from Scrapers import scraper_urbantv as m
try:
    dados = m.baixar_json(m.BASE + '/canais.json')
    print('OK canais:', len(dados.get('canais', [])), flush=True)
except Exception:
    traceback.print_exc()
