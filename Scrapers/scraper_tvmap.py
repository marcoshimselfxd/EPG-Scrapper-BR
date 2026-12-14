#!/usr/bin/env python3
# O tvmap.com.br parou de paginar pela API: /api/Programacao ignora o parâmetro `grid`
# e devolve sempre a mesma janela de 3h (`nextGridUrl` fixo), o que fazia o loop antigo
# salvar o mesmo bloco 50 vezes (98% de duplicados, só 1 dia). Desde 02/12/2026 o
# caminho que funciona é a página com a data na URL, cujo payload Nuxt (RSC) traz a
# grade completa daquele dia com todos os canais. Ver AGENTS.md da raiz.
import re
from datetime import datetime, timedelta, timezone
import xml.etree.ElementTree as ET
import os

try:
    import requests
except ImportError:  # o workflow instala `requests`
    requests = None

DIAS_PARA_FRENTE = 4
BASE_URL = 'https://tvmap.com.br'
# Rota que devolve TODOS os canais (a `Principais` só traz ~20).
ROTA = 'Programacao'
FUSO_BR = timezone(timedelta(hours=-3))

MESES = ['jan', 'fev', 'mar', 'abr', 'mai', 'jun',
         'jul', 'ago', 'set', 'out', 'nov', 'dez']
MESES_ABREV = {'jan': 1, 'fev': 2, 'mar': 3, 'abr': 4, 'mai': 5, 'jun': 6,
               'jul': 7, 'ago': 8, 'set': 9, 'out': 10, 'nov': 11, 'dez': 12}

# Uma exibição no payload: "<titulo>",["Date","<iso>"],["Date","<iso>"],"<desc>"
PAT_EXIB = re.compile(
    r'"((?:[^"\\]|\\.)*)",\["Date","(\d{4}-\d{2}-\d{2}T[\d:\.]+Z)"\],'
    r'\["Date","(\d{4}-\d{2}-\d{2}T[\d:\.]+Z)"\],"((?:[^"\\]|\\.)*)"')
# Bloco do canal na RSC, em duas variantes observadas:
#   },<num>,"<nome>","<icone>",...   (shardId numérico)
#   },"<nome>","<icone>",...         (shardId como string)
# O nome é sempre o primeiro literal depois do bloco {..}; o ícone vem em seguida.
PAT_CANAL = re.compile(
    r'\{"tvChannelID":\d+,"displayName":\d+,.*?"exhibitions":\d+\},'
    r'(?:\d+,)?"((?:[^"\\]|\\.)*)"')


def url_do_dia(dia):
    """Monta a URL da grade do dia. O site usa `dd-mmm-aaaa`, ex.: 06-dez-2026."""
    return f'{BASE_URL}/{ROTA}/{dia.day:02d}-{MESES[dia.month - 1]}-{dia.year}/12.00hs'


def baixar(url):
    if requests is None:
        raise RuntimeError('requests não instalado')
    r = requests.get(url, timeout=40, headers={'User-Agent': 'Mozilla/5.0'})
    r.raise_for_status()
    return r.text


def parse_pagina(html):
    """Extrai {canal: [(inicio, fim, titulo, desc), ...]} do payload Nuxt da página."""
    marcadores = []
    for m in PAT_CANAL.finditer(html):
        marcadores.append((m.start(), 'canal', m.group(1)))
    for m in PAT_EXIB.finditer(html):
        marcadores.append((m.start(), 'exib', m.groups()))
    marcadores.sort()

    canais = {}
    atual = None
    for _, tipo, dado in marcadores:
        if tipo == 'canal':
            nome = dado.strip()
            # Em alguns dias o próprio payload traz o arquivo do ícone no lugar do
            # nome (ex.: "ch/726.jpg" em vez de "Sabor & Arte"): ignora o canal.
            if not nome or '.jpg' in nome.lower() or nome.startswith('ch/'):
                atual = None
                continue
            atual = nome
            canais.setdefault(atual, [])
        elif atual is not None:
            titulo, ini, fim, desc = dado
            try:
                # O payload guarda UTC; o EPG tem que sair em horário de Brasília.
                i = datetime.strptime(ini[:19], '%Y-%m-%dT%H:%M:%S').replace(
                    tzinfo=timezone.utc).astimezone(FUSO_BR).replace(tzinfo=None)
                f = datetime.strptime(fim[:19], '%Y-%m-%dT%H:%M:%S').replace(
                    tzinfo=timezone.utc).astimezone(FUSO_BR).replace(tzinfo=None)
            except ValueError:
                continue
            canais[atual].append((i, f, titulo, desc))
    return canais


def extrair_todos():
    """Varre os dias do horizonte e junta tudo, sem duplicar exibição repetida."""
    hoje = datetime.now(FUSO_BR).replace(tzinfo=None, hour=0, minute=0, second=0, microsecond=0)
    todos = {}
    vistos = set()
    for offset in range(DIAS_PARA_FRENTE + 1):
        dia = hoje + timedelta(days=offset)
        url = url_do_dia(dia)
        try:
            canais = parse_pagina(baixar(url))
        except Exception as erro:
            print(f'  {dia:%d/%m}: falhou ({erro})')
            continue
        novos = 0
        for nome, exibicoes in canais.items():
            for ini, fim, titulo, desc in exibicoes:
                chave = (nome, ini, fim, titulo)
                if chave in vistos:
                    continue
                vistos.add(chave)
                todos.setdefault(nome, []).append((ini, fim, titulo, desc))
                novos += 1
        print(f'  {dia:%d/%m}: {len(canais)} canais, {novos} exibições novas')
    return todos


def gerar_xml(caminho_saida):
    hoje = datetime.now(FUSO_BR).replace(tzinfo=None, hour=0, minute=0, second=0, microsecond=0)
    data_limite = hoje + timedelta(days=DIAS_PARA_FRENTE + 1)

    print('Varrendo a grade do tvmap...')
    todos_canais = extrair_todos()
    print(f'Canais: {len(todos_canais)}')

    root = ET.Element('tv')
    root.set('generator-info-name', 'Scraper TVMap')

    total_eventos = 0
    for nome, exibicoes in sorted(todos_canais.items()):
        channel = ET.SubElement(root, 'channel')
        channel.set('id', nome)
        display = ET.SubElement(channel, 'display-name')
        display.text = nome

        for inicio, fim, titulo, desc_texto in sorted(exibicoes):
            if inicio < hoje or inicio > data_limite or fim <= inicio:
                continue

            p = ET.SubElement(root, 'programme')
            p.set('start', inicio.strftime('%Y%m%d%H%M%S') + ' -0300')
            p.set('stop', fim.strftime('%Y%m%d%H%M%S') + ' -0300')
            p.set('channel', nome)

            titulo_el = ET.SubElement(p, 'title')
            titulo_el.text = titulo

            if desc_texto:
                desc = ET.SubElement(p, 'desc')
                desc.text = desc_texto

            total_eventos += 1

    tree = ET.ElementTree(root)
    tree.write(caminho_saida, encoding='utf-8', xml_declaration=True)

    print(f'Eventos: {total_eventos}')
    print(f'XML salvo em: {caminho_saida}')
    # O piso de eventos fica só no workflow (.github/workflows/epg_tvmap.yml, 1500).
    # Já houve um piso duplicado aqui (3000) que derrubou o Action num dia normal
    # com 2973 eventos. Não repetir o limiar em dois lugares.


if __name__ == '__main__':
    caminho = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'epg_tvmap.xml')
    gerar_xml(caminho)
