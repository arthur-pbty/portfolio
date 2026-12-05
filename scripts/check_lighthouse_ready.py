#!/usr/bin/env python3
"""Vérifie la préparation SEO et les fichiers générés. Ne remplace pas un audit Lighthouse réel."""
import gzip
import json
import os
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from bs4 import BeautifulSoup
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
DIST=ROOT/'dist'
CONFIG=json.loads((ROOT/'site-settings.json').read_text())
BASE=os.environ.get('SITE_URL',CONFIG['site_url']).strip().rstrip('/')
assert BASE.startswith('https://'), BASE
for file,slug in [('index.html','/'),('mentions-legales.html','/mentions-legales'),('confidentialite.html','/confidentialite')]:
    raw=(DIST/file).read_text(encoding='utf-8')
    page=BeautifulSoup(raw,'html.parser')
    assert page.html.get('lang')=='fr',file
    assert page.title and page.title.get_text(strip=True),file
    assert page.select_one('meta[name=description]'),file
    assert page.select_one('link[rel=canonical]').get('href')==BASE+slug,(file,'canonical')
    assert page.select_one('meta[property="og:url"]').get('content')==BASE+slug,(file,'og:url')
    assert page.select_one('meta[property="og:image"]').get('content')==BASE+'/og/portfolio.jpg',file
    assert page.select_one('meta[name="twitter:card"]').get('content')=='summary_large_image',file
    assert '__' not in raw,file
    for el in page.select('[src]'):
        src=el.get('src')
        if src and src.startswith('/'):
            assert (DIST/src.lstrip('/')).exists(),(file,src)
    for el in page.select('link[rel=stylesheet]'):
        src=el.get('href')
        if src and src.startswith('/'):
            assert (DIST/src.lstrip('/')).exists(),(file,src)
    assert (DIST/(file+'.br')).exists(),file
    with gzip.open(DIST/(file+'.gz'),'rb') as z:
        assert z.read()==(DIST/file).read_bytes(),file
    print('OK:',file,'canonical, OG, Twitter, compression')
index=BeautifulSoup((DIST/'index.html').read_text(),'html.parser')
assert len(index.select('h1'))==1
assert index.select_one('a.skip-link[href="#contenu"]')
assert index.select_one('script[type="application/ld+json"]')
profile=json.loads(index.select_one('script[type="application/ld+json"]').string)
assert any(item.get('@type')=='Person' for item in profile['@graph'])
assert len(index.select('.sponsor-card'))==2
assert len(index.select('.photo'))==4
with Image.open(DIST/'og/portfolio.jpg') as preview: assert preview.size==(1200,630)
urls=[x.text for x in ET.parse(DIST/'sitemap.xml').iter() if x.tag.endswith('loc')]
assert urls==[BASE+'/',BASE+'/mentions-legales',BASE+'/confidentialite'],urls
robots=(DIST/'robots.txt').read_text()
assert f'Sitemap: {BASE}/sitemap.xml' in robots
assert (DIST/'favicon.ico').exists()
assert (DIST/'errors/404.html').exists()
assert all(not i.get('src','').startswith('photos/') for i in index.select('img'))
print('OK: favicon, image de partage, liens sociaux, sitemap, robots, JSON-LD, accessibilité de base')
print('OK: '+str(len(list(DIST.rglob('*'))))+' éléments générés')
print('Attention: un audit Lighthouse sur le domaine HTTPS public reste nécessaire.')
