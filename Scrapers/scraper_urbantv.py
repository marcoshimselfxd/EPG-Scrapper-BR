#!/usr/bin/env python3
# O urbantv mudou de endereço em 14/12/2026: o antigo
# https://urbantv.com.br/grade/data/<slug>.json passou a responder 301 para
# https://guide.urbantv.com.br/ (HTML), o que dava JSONDecodeError em todos os
# canais no runner. O JSON agora está em
# https://guide.urbantv.com.br/dados/v1/<codigo>/br/<dia>.json, com a lista de
# canais em .../dados/v1/canais.json. Ver AGENTS.md da raiz.
import requests
import time
from datetime import datetime, timedelta, timezone
import xml.etree.ElementTree as ET
import os

try:
    # Em 16/12/2026 o site passou a responder HTML (página de bloqueio) no lugar
    # do JSON para o IP do runner, de forma intermitente. O curl_cffi imita o
    # Chrome (TLS/HTTP2/headers) e costuma passar; é o fallback quando o
    # `requests` recebe HTML.
    from curl_cffi import requests as requests_chrome
except ImportError:
    requests_chrome = None

DIAS_PARA_FRENTE = 4
BASE = 'https://guide.urbantv.com.br/dados/v1'
MERCADO = 'br'
FUSO_BR = timezone(timedelta(hours=-3))

CABECALHOS = {
    'User-Agent': ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
                   '(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'),
    'Accept': 'application/json, text/plain, */*',
    'Accept-Language': 'pt-BR,pt;q=0.9',
    'Referer': 'https://guide.urbantv.com.br/',
}

# O TiviMate casa o canal pelo NOME. O EPG sempre usou "Urban Movie" etc., então
# mantemos esses nomes mesmo que o site hoje escreva "Ürban Movies".
NOMES = {
    'urban-movies': 'Urban Movie',
    'urban-series': 'Urban Series',
    'urban-docs': 'Urban Docs',
    'urban-travel': 'Urban Travel',
    'urban-drive': 'Urban Drive',
    'urban-retro': 'Urban Retro',
    'urban-kids': 'Urban Kids',
    'otaku': 'Otaku',
    'moove-cine': 'Moove Cine',
    'moove-cult': 'Moove Cult',
    'moove-explore': 'Moove Explore',
    'villa-kids': 'Villa Kids',
    'zookids': 'ZooKids',
}


def baixar_json(url):
    ultimo_erro = None
    # Em 10/12, 12/12 e 16/12 o site rejeitou as requisições do runner. Tentar
    # de novo com espera, tentar o Chrome emulado e, se falhar, dizer o que
    # aconteceu (HTTP? HTML?) em vez de deixar o XML sair vazio em silêncio.
    for tentativa in range(1, 6):
        try:
            r = requests.get(url, timeout=20, headers=CABECALHOS)
        except Exception as erro:
            ultimo_erro = erro
            r = None
        if r is not None:
            if r.status_code == 404:
                raise RuntimeError('não encontrado (HTTP 404)')
            if r.status_code == 200:
                try:
                    return r.json()
                except Exception:
                    ultimo_erro = RuntimeError(
                        f'resposta não é JSON (HTTP {r.status_code}, '
                        f'content-type {r.headers.get("content-type")}, '
                        f'server {r.headers.get("server")}): {r.text[:300]!r}')
            else:
                ultimo_erro = RuntimeError(
                    f'HTTP {r.status_code} (server {r.headers.get("server")}): '
                    f'{r.text[:200]!r}')
        if requests_chrome is not None:
            try:
                rc = requests_chrome.get(url, timeout=20, impersonate='chrome')
                if rc.status_code == 404:
                    raise RuntimeError('não encontrado (HTTP 404)')
                if rc.status_code == 200:
                    return rc.json()
                ultimo_erro = RuntimeError(
                    f'curl_cffi HTTP {rc.status_code}: {rc.text[:200]!r}')
            except RuntimeError:
                raise
            except Exception as erro:
                ultimo_erro = erro
        if tentativa < 5:
            time.sleep(3 * tentativa)
    raise RuntimeError(f'{type(ultimo_erro).__name__}: {str(ultimo_erro)[:300]}')


def descobrir_canais():
    dados = baixar_json(f'{BASE}/canais.json')
    canais = []
    for canal in dados.get('canais', []):
        codigo = canal.get('codigo')
        if not codigo:
            continue
        sinais = canal.get('sinais') or []
        if not any(sinal.get('mercado') == MERCADO for sinal in sinais):
            continue
        nome = NOMES.get(codigo) or canal.get('nome') or codigo
        canais.append((nome, codigo))
    return canais


def extrair_canal(codigo, hoje_inicio):
    programas = []
    vistos = set()
    for offset in range(DIAS_PARA_FRENTE + 1):
        dia = hoje_inicio + timedelta(days=offset)
        dados = baixar_json(f'{BASE}/{codigo}/{MERCADO}/{dia:%Y-%m-%d}.json')
        for prog in dados.get('programas', []):
            try:
                inicio = datetime.fromisoformat(prog['inicio'])
                fim = datetime.fromisoformat(prog['fim'])
            except Exception:
                continue
            if inicio.tzinfo is not None:
                inicio = inicio.astimezone(FUSO_BR).replace(tzinfo=None)
                fim = fim.astimezone(FUSO_BR).replace(tzinfo=None)
            # A arquivo de um dia traz também a madrugada do dia anterior:
            # o filtro por data e o `vistos` evitam duplicar.
            chave = (inicio, fim, prog.get('titulo'))
            if chave in vistos:
                continue
            vistos.add(chave)
            programas.append((inicio, fim, prog))
    return programas


def gerar_xml(caminho_saida):
    root = ET.Element('tv')
    root.set('generator-info-name', 'Scraper UrbanTV')

    hoje_inicio = datetime.now(FUSO_BR).replace(tzinfo=None, hour=0, minute=0, second=0, microsecond=0)
    data_limite = hoje_inicio + timedelta(days=DIAS_PARA_FRENTE + 1)

    total_eventos = 0
    canais_no_xml = 0
    falhas = 0

    try:
        canais = descobrir_canais()
    except Exception as erro:
        print(f'falha ao listar canais: {erro}')
        canais = []
    if not canais:
        # Se só o canais.json estiver bloqueado, ainda dá para baixar a grade
        # com a lista conhecida de canais.
        print('usando a lista de canais conhecida')
        canais = [(nome, codigo) for codigo, nome in NOMES.items()]
    print(f'Canais descobertos: {len(canais)}')

    for nome, codigo in canais:
        try:
            programas = extrair_canal(codigo, hoje_inicio)
        except Exception as erro:
            falhas += 1
            print(f'  falha em {nome}: {erro}')
            continue

        channel = ET.SubElement(root, 'channel')
        channel.set('id', nome)
        display = ET.SubElement(channel, 'display-name')
        display.text = nome
        canais_no_xml += 1

        for inicio, fim, prog in sorted(programas, key=lambda item: item[0]):
            if inicio < hoje_inicio or inicio > data_limite:
                continue
            # Eventos de duração zero virariam blocos inválidos no player.
            if fim <= inicio:
                continue

            p = ET.SubElement(root, 'programme')
            p.set('start', inicio.strftime('%Y%m%d%H%M%S') + ' -0300')
            p.set('stop', fim.strftime('%Y%m%d%H%M%S') + ' -0300')
            p.set('channel', nome)

            title = ET.SubElement(p, 'title')
            title.text = prog.get('titulo', '')

            desc_texto = prog.get('sinopse') or ''
            if desc_texto:
                desc = ET.SubElement(p, 'desc')
                desc.text = desc_texto

            if prog.get('ano'):
                date = ET.SubElement(p, 'date')
                date.text = str(prog['ano'])

            elenco = prog.get('elenco') or []
            direcao = prog.get('direcao') or []
            if elenco or direcao:
                credits = ET.SubElement(p, 'credits')
                if elenco:
                    actor = ET.SubElement(credits, 'actor')
                    actor.text = ', '.join(elenco)
                if direcao:
                    director = ET.SubElement(credits, 'director')
                    director.text = ', '.join(direcao)

            total_eventos += 1

    tree = ET.ElementTree(root)
    tree.write(caminho_saida, encoding='utf-8', xml_declaration=True)

    print(f'Canais no XML: {canais_no_xml}/{len(canais)} (falhas: {falhas})')
    print(f'Eventos extraídos: {total_eventos}')
    print(f'XML salvo em: {caminho_saida}')


if __name__ == '__main__':
    caminho = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'epg_urbantv.xml')
    gerar_xml(caminho)
