#!/usr/bin/env python3
import requests
import time
from datetime import datetime, timedelta
import xml.etree.ElementTree as ET
import os

DIAS_PARA_FRENTE = 4

CANAIS_PTBR = [
    ('Otaku', 'otaku'),
    ('Urban Docs', 'docs'),
    ('Urban Drive', 'drive'),
    ('Urban Kids', 'kids'),
    ('Urban Movie', 'movie'),
    ('Urban Retro', 'retro'),
    ('Urban Series', 'series'),
    ('Urban Travel', 'travel'),
    ('ZooKids', 'zookids'),
    ('Moove Cine', 'moove-cine'),
    ('Moove Cult', 'moove-cult'),
    ('Moove Explore', 'moove-explore'),
    ('Villa Kids', 'villa-kids'),
]

def extrair_canal(nome, slug):
    timestamp = int(time.time() * 1000)
    url = f'https://urbantv.com.br/grade/data/{slug}.json?t={timestamp}'
    ultimo_erro = None
    # Em 10/12 e 12/12 o site rejeitou todas as requisições do runner e o
    # `except: pass` fez o XML sair vazio em silêncio. Tentar de novo e logar.
    for tentativa in range(1, 4):
        try:
            r = requests.get(url, timeout=20, headers={'User-Agent': 'Mozilla/5.0'})
        except Exception as erro:
            ultimo_erro = erro
            if tentativa < 3:
                time.sleep(2 * tentativa)
            continue
        if r.status_code == 404:
            # Canal removido do site (ex.: Otaku): não há o que tentar de novo.
            raise RuntimeError('canal não existe mais (HTTP 404)')
        if r.status_code != 200:
            ultimo_erro = RuntimeError(f'HTTP {r.status_code}')
            if tentativa < 3:
                time.sleep(2 * tentativa)
            continue
        try:
            return r.json().get('programs', [])
        except Exception as erro:
            ultimo_erro = erro
            if tentativa < 3:
                time.sleep(2 * tentativa)
    raise RuntimeError(f'{type(ultimo_erro).__name__}: {str(ultimo_erro)[:150]}')

def gerar_xml(caminho_saida):
    root = ET.Element('tv')
    root.set('generator-info-name', 'Scraper UrbanTV')
    
    hoje_inicio = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    data_limite = hoje_inicio + timedelta(days=DIAS_PARA_FRENTE)
    
    total_eventos = 0
    canais_no_xml = 0
    falhas = 0
    
    for nome, slug in CANAIS_PTBR:
        try:
            programs = extrair_canal(nome, slug)
            
            channel = ET.SubElement(root, 'channel')
            channel.set('id', nome)
            display = ET.SubElement(channel, 'display-name')
            display.text = nome
            canais_no_xml += 1
            
            for prog in programs:
                start_utc = datetime.fromisoformat(prog['start'].replace('Z', '+00:00'))
                stop_utc = datetime.fromisoformat(prog['stop'].replace('Z', '+00:00'))
                
                start_brasil = (start_utc - timedelta(hours=3)).replace(tzinfo=None)
                stop_brasil = (stop_utc - timedelta(hours=3)).replace(tzinfo=None)
                
                if start_brasil < hoje_inicio:
                    continue
                if start_brasil > data_limite:
                    continue
                # A própria fonte entrega eventos de duração zero (stop == start),
                # que viram blocos inválidos no player: descarta.
                if stop_brasil <= start_brasil:
                    continue
                
                p = ET.SubElement(root, 'programme')
                p.set('start', start_brasil.strftime('%Y%m%d%H%M%S') + ' -0300')
                p.set('stop', stop_brasil.strftime('%Y%m%d%H%M%S') + ' -0300')
                p.set('channel', nome)
                
                title = ET.SubElement(p, 'title')
                title.text = prog['title']
                
                desc_texto = prog.get('description', '')
                if desc_texto and not desc_texto.endswith('.'):
                    desc_texto += '...'
                
                if desc_texto:
                    desc = ET.SubElement(p, 'desc')
                    desc.text = desc_texto
                
                if prog.get('year'):
                    date = ET.SubElement(p, 'date')
                    date.text = prog['year']
                
                if prog.get('actors'):
                    credits = ET.SubElement(p, 'credits')
                    actor = ET.SubElement(credits, 'actor')
                    actor.text = ', '.join(prog['actors'])
                
                total_eventos += 1
        
        except Exception as erro:
            falhas += 1
            print(f'  falha em {nome}: {erro}')
    
    tree = ET.ElementTree(root)
    tree.write(caminho_saida, encoding='utf-8', xml_declaration=True)
    
    print(f'Canais no XML: {canais_no_xml}/{len(CANAIS_PTBR)} (falhas: {falhas})')
    print(f'Eventos extraídos: {total_eventos}')
    print(f'XML salvo em: {caminho_saida}')

if __name__ == '__main__':
    caminho = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'epg_urbantv.xml')
    gerar_xml(caminho)
