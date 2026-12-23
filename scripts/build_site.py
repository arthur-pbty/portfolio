#!/usr/bin/env python3
"""Prépare les pages, optimise les photos, crée des assets versionnés et précompresse dist/.
Dépendances : Pillow (images et OG), BeautifulSoup (HTML), brotli (compression).
Le serveur Rust fonctionne aussi avec le dist/ déjà fourni, sans Python en production.
"""
from __future__ import annotations

import gzip
import html
import json
import hashlib
import os
import re
import shutil
import subprocess
from pathlib import Path
from urllib.parse import urlparse
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / 'site'
DIST = ROOT / 'dist'
try:
    import brotli
except ImportError:
    brotli = None
try:
    from PIL import Image, ImageOps, ImageDraw, ImageFont
except ImportError:
    Image = ImageOps = ImageDraw = ImageFont = None



CONFIG = ROOT / 'site-settings.json'
SETTINGS = json.loads(CONFIG.read_text(encoding='utf-8'))
BASE_URL = os.environ.get('SITE_URL', SETTINGS['site_url']).strip().rstrip('/')
url_parts = urlparse(BASE_URL)
if url_parts.scheme != 'https' or not url_parts.netloc or url_parts.path not in ('', '/') or url_parts.query or url_parts.fragment:
    raise SystemExit('SITE_URL doit être une URL HTTPS absolue, ex. https://portfolio.arthurp.fr')
SOCIAL_IMAGE = BASE_URL + '/og/portfolio.jpg'
SOCIAL_IMAGE_EN = BASE_URL + '/og/portfolio-en.jpg'

# Pages publiques : fichier source (dans site/) -> URL propre. Les pages anglaises sont sous /en/.
PAGES = {
    'index.html': '/',
    'mentions-legales.html': '/mentions-legales',
    'confidentialite.html': '/confidentialite',
    'en/index.html': '/en/',
    'en/legal-notice.html': '/en/legal-notice',
    'en/privacy.html': '/en/privacy',
}
# Chaque page française et sa traduction (hreflang du sitemap)
TRANSLATIONS = {'/': '/en/', '/mentions-legales': '/en/legal-notice', '/confidentialite': '/en/privacy'}


def font(size: int, bold: bool = False):
    """Polices du site (woff2, licence OFL, dans scripts/fonts) : l'image d'aperçu a la même typographie que les pages,
    même dans l'image Docker de construction qui n'a aucune police système."""
    fonts = Path(__file__).resolve().parent / 'fonts'
    f = ImageFont.truetype(str(fonts / ('space-grotesk.woff2' if bold else 'dm-sans.woff2')), size)
    f.set_variation_by_name('Bold' if bold else 'Regular')
    return f


def generate_social_card(CARD: dict, filename: str) -> None:
    """Une vraie image d'aperçu sans service externe ni photo non autorisée (une par langue)."""
    output = DIST / 'og' / filename
    output.parent.mkdir(parents=True,exist_ok=True)
    if Image is None:
        raise SystemExit('Pillow est nécessaire pour générer og/portfolio.jpg. Exécute pip install -r requirements-build.txt')
    supplied = SITE / 'og-cover.jpg'
    if supplied.exists():
        with Image.open(supplied) as origin:
            im = ImageOps.fit(ImageOps.exif_transpose(origin).convert('RGB'), (1200,630), method=Image.Resampling.LANCZOS, centering=(0.5,0.5))
            im.save(output, quality=88, optimize=True, progressive=True, exif=b'')
        return
    img=Image.new('RGB',(1200,630),'#f8f5ec')
    draw=ImageDraw.Draw(img)
    # Dossier éditorial avec bleu cobalt, jaune et vert sauge (comme le site).
    draw.rectangle((0,0,1200,18), fill='#2447d8')
    draw.rectangle((743,18,1200,630), fill='#dcebe2')
    draw.polygon([(745,18),(1200,18),(1200,350),(845,570)],fill='#cddbe3')
    # Deux panneaux graphiques pour les deux passions.
    draw.polygon([(800,69),(1092,32),(1172,430),(882,477)],fill='#2447d8')
    draw.polygon([(813,94),(1100,77),(1133,402),(864,433)],fill='#c1d8df')
    # Voile stylisée sur un mer cobalt.
    draw.polygon([(845,300),(1143,292),(1133,400),(865,411)],fill='#24649e')
    draw.line((986,115,984,370),fill='#173852',width=6)
    draw.polygon([(979,125),(870,331),(976,327)],fill='#fff7e8')
    draw.polygon([(996,179),(1098,333),(995,330)],fill='#e7ec7b')
    draw.polygon([(911,351),(1089,351),(1065,370),(933,375)], fill='#172b40')
    # seconde vignette "code" en bas, décalée façon collage.
    draw.rounded_rectangle((870,438,1171,588),radius=4,fill='#102848')
    draw.rounded_rectangle((885,450,1156,575),radius=2,fill='#192d4d')
    draw.text((903,472),CARD['code1'],font=font(25,True),fill='#e7ec7b')
    draw.text((903,522),CARD['code2'],font=font(17),fill='#c8dce3')
    draw.text((58,56),CARD['kicker'],font=font(18,True),fill='#2447d8')
    draw.line((58,94,689,94),fill='#2447d8',width=2)
    draw.text((55,135),'ARTHUR',font=font(91,True),fill='#1e252b')
    draw.text((55,232),'PUECHBERTY.',font=font(67,True),fill='#2447d8')
    draw.rounded_rectangle((55,358,666,415),radius=2,fill='#e7ec7b')
    draw.text((70,368),CARD['badge'],font=font(28,True),fill='#1e252b')
    draw.text((58,459),CARD['d1'],font=font(23),fill='#233044')
    draw.text((58,495),CARD['d2'],font=font(23),fill='#233044')
    draw.line((58,575,691,575),fill='#9baab2',width=1)
    draw.text((58,587),CARD['foot'],font=font(14,True),fill='#263551')
    img.save(output, 'JPEG', quality=85, optimize=True, progressive=True, exif=b'')


def improve_html_images(html_text: str) -> str:
    soup=BeautifulSoup(html_text,'html.parser')
    for img in list(soup.select('img[src]')):
        location=img.get('src','').lstrip('/')
        if not (location.startswith('photos/') or location.startswith('logos/')): continue
        corresponding=DIST/location
        if not corresponding.exists():
            # Illustration SVG déjà dans le HTML ; ne pas charger de fausse image 404.
            img.decompose()
            continue
        if Image is None: continue
        with Image.open(corresponding) as probe:
            w,h=probe.size
        img['width']=str(w);img['height']=str(h)
        if location.startswith('photos/'):
            source_stem=Path(location).stem
            candidates=[]
            for width in (400,720,1100,1600):
                rel=f'photos/{source_stem}-{width}.webp'
                if (DIST/rel).exists():candidates.append(f'/{rel} {width}w')
            if candidates:
                img['srcset']=', '.join(candidates)
                img['sizes']='(max-width: 740px) 90vw, (max-width: 1100px) 50vw, 620px'
                img['data-zoom-src']='/'+location
        # Toujours des chemins absolus, compatibles avec les URLs sans extension.
        img['src']='/'+location
    return str(soup)


def improve_html_metadata(html_text: str, page: str) -> str:
    path=PAGES[page]
    replacements={
        '__CANONICAL_URL__':BASE_URL+path,
        '__OG_IMAGE_URL__':SOCIAL_IMAGE_EN if page.startswith('en/') else SOCIAL_IMAGE,
        '__SITE_URL__':BASE_URL,
    }
    for placeholder,replacement in replacements.items():
        html_text=html_text.replace(placeholder,replacement)
    if page in ('index.html','en/index.html'): html_text=improve_html_images(html_text)
    return html_text


def css_minify(css: str) -> str:
    """Compactage conservateur du CSS : chaînes et échappements préservés."""
    out = []
    i, n = 0, len(css)
    quote = None
    while i < n:
        c = css[i]
        if quote:
            out.append(c)
            if c == '\\' and i + 1 < n:
                i += 1
                out.append(css[i])
            elif c == quote:
                quote = None
            i += 1
            continue
        if c in "\"'":
            quote = c
            out.append(c)
            i += 1
            continue
        if c == '/' and i + 1 < n and css[i+1] == '*':
            end = css.find('*/', i+2)
            i = end+2 if end >= 0 else n
            continue
        if c.isspace():
            j = i+1
            while j < n and css[j].isspace():
                j += 1
            before = out[-1] if out else ''
            after = css[j] if j < n else ''
            if before and after and before not in '{:;,(>}' and after not in '{};:,>':
                out.append(' ')
            i = j
            continue
        out.append(c)
        i += 1
    return ''.join(out).strip()


def js_compact(js: str) -> str:
    # Terser (facultatif) fournit une minification syntaxique plus poussée.
    if shutil.which('terser'):
        result = subprocess.run(['terser', '--compress', '--mangle', '--ecma', '2018'],
                                input=js, text=True, capture_output=True, check=False)
        if result.returncode == 0 and result.stdout.strip():
            return result.stdout
        print('Terser a échoué, compactage conservateur utilisé.')
    # Ne touche pas aux chaînes, template literals ni à l'insertion automatique de ;
    # afin de conserver les animations et la visionneuse à l'identique.
    lines = []
    for line in js.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith('//'):
            continue
        lines.append(stripped)
    return '\n'.join(lines) + '\n'


def asset(filename: str, payload: bytes) -> str:
    digest = hashlib.sha256(payload).hexdigest()[:12]
    path = Path(filename)
    name = f'assets/{path.stem}.{digest}{path.suffix}'
    dest = DIST / name
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(payload)
    return name


def espaces_insecables(html: str) -> str:
    """Espace insécable avant « ? ! ; : » % € · » et après « « », pour qu'une ligne ne commence jamais par un signe seul. Balises, scripts et code intacts."""
    morceaux = re.split(r'(<(?:script|style|pre|code|textarea)\b.*?</(?:script|style|pre|code|textarea)>|<[^>]+>)', html, flags=re.S)
    return ''.join(m if m.startswith('<') else re.sub(r' (?=[?!;:»%€·])|(?<=«) ', '\u00a0', m) for m in morceaux)


def minimize_html(text: str) -> str:
    text = re.sub(r'<!--.*?-->', '', text, flags=re.S)
    text = re.sub(r'>\s*\n\s*<', '><', text)
    return espaces_insecables(text).strip() + '\n'


def optimize_images() -> None:
    for folder in ('photos', 'logos'):
        source=SITE/folder
        output=DIST/folder
        output.mkdir(parents=True,exist_ok=True)
        for original in source.iterdir():
            if not original.is_file() or original.suffix.lower() not in ('.jpg','.jpeg','.png','.webp','.avif','.svg'):
                continue
            target=output/original.name
            if Image is None or original.suffix.lower() in ('.svg','.avif'):
                shutil.copy2(original,target)
                continue
            try:
                with Image.open(original) as opened:
                    im=ImageOps.exif_transpose(opened)
                    if folder=='photos':
                        image=im.convert('RGB')
                        image.thumbnail((2000,2000), Image.Resampling.LANCZOS)
                        if original.suffix.lower() in ('.jpg','.jpeg'):
                            image.save(target,'JPEG',quality=83,optimize=True,progressive=True,exif=b'')
                        elif original.suffix.lower()=='.webp':
                            image.save(target,'WEBP',quality=83,method=6,exif=b'')
                        else:
                            image.save(target,'PNG',optimize=True)
                        # Image adaptée à la taille d'affichage ; l'original optimisé reste disponible au zoom.
                        for desired in (400,720,1100,1600):
                            if image.width < desired-80: continue
                            thumb=image.copy()
                            thumb.thumbnail((desired,desired*4),Image.Resampling.LANCZOS)
                            if thumb.width < desired*0.6:continue
                            webp=output/f'{original.stem}-{desired}.webp'
                            thumb.save(webp,'WEBP',quality=80,method=6,exif=b'')
                    else:
                        # Affichés sur 58 px de haut au plus : quatre fois cette taille suffit aux écrans les plus fins et à l'impression.
                        im.thumbnail((900,232),Image.Resampling.LANCZOS)
                        if original.suffix.lower() in ('.jpg','.jpeg'):
                            im.convert('RGB').save(target,'JPEG',quality=86,optimize=True,progressive=True,exif=b'')
                        elif original.suffix.lower()=='.webp':
                            im.save(target,'WEBP',quality=86,method=6,exif=b'')
                        else:
                            im.save(target,'PNG',optimize=True)
            except Exception as exc:
                print(f'Image non optimisée: {original.name}: {exc}')
                shutil.copy2(original,target)
            print(f'Image: {original.name} {original.stat().st_size} -> {target.stat().st_size} octets')


def precompress() -> None:
    count = 0
    for file in list(DIST.rglob('*')):
        if not file.is_file() or file.suffix not in ('.html', '.css', '.js', '.svg', '.txt', '.xml', '.json', '.webmanifest'):
            continue
        data = file.read_bytes()
        if len(data) < 256:
            continue
        with (file.parent / (file.name + '.gz')).open('wb') as handle:
            with gzip.GzipFile(filename='', mode='wb', fileobj=handle, compresslevel=9, mtime=0) as stream:
                stream.write(data)
        if brotli:
            (file.parent / (file.name + '.br')).write_bytes(brotli.compress(data, quality=11))
        count += 1
    print(f'{count} assets précompressés (gzip' + (', Brotli' if brotli else '') + ')')


def main() -> None:
    if DIST.exists():shutil.rmtree(DIST)
    DIST.mkdir(parents=True)
    # Polices hébergées par le site : une @font-face en tête de chaque feuille de style, et deux préchargées par les pages.
    fonts={name:'/'+asset(f'{name}.woff2',(ROOT/'scripts'/'fonts'/f'{name}.woff2').read_bytes()) for name in ('dm-sans','space-grotesk','dm-mono-400','dm-mono-500')}
    font_css=''.join(f'@font-face{{font-family:"{family}";src:url({fonts[name]}) format("woff2");font-weight:{weight};font-display:swap}}'
                     for family,name,weight in (('DM Sans','dm-sans','100 1000'),('Space Grotesk','space-grotesk','300 700'),('DM Mono','dm-mono-400','400'),('DM Mono','dm-mono-500','500')))
    main_css=asset('site.css',(font_css+css_minify((SITE/'site.css').read_text(encoding='utf-8'))).encode('utf-8'))
    legal_css=asset('legal.css',(font_css+css_minify((SITE/'legal.css').read_text(encoding='utf-8'))).encode('utf-8'))
    error_css=asset('error.css',(font_css+css_minify((SITE/'error.css').read_text(encoding='utf-8'))).encode('utf-8'))
    main_js=asset('app.js',js_compact((SITE/'app.js').read_text(encoding='utf-8')).encode('utf-8'))
    assets={'__FONT_SANS__':fonts['dm-sans'],'__FONT_DISPLAY__':fonts['space-grotesk'],'__MAIN_CSS__':'/'+main_css,'__LEGAL_CSS__':'/'+legal_css,'__ERROR_CSS__':error_css,'__APP_JS__':'/'+main_js}
    optimize_images()
    generate_social_card(SETTINGS['card'],'portfolio.jpg')
    generate_social_card(SETTINGS['card_en'],'portfolio-en.jpg')
    for filename in PAGES:
        txt=(SITE/filename).read_text(encoding='utf-8')
        for placeholder,replacement in assets.items():txt=txt.replace(placeholder,replacement)
        txt=improve_html_metadata(txt,filename)
        (DIST/filename).parent.mkdir(parents=True,exist_ok=True)
        (DIST/filename).write_text(minimize_html(txt),encoding='utf-8')
    for lang in ('','en'):
        errors=DIST/'errors'/lang;errors.mkdir(parents=True,exist_ok=True)
        for code in (403,404,405,500,503):
            txt=(SITE/'errors'/lang/f'{code}.html').read_text(encoding='utf-8')
            for placeholder,replacement in assets.items():txt=txt.replace(placeholder,replacement)
            (errors/f'{code}.html').write_text(minimize_html(txt),encoding='utf-8')
    shutil.copy2(SITE/'favicon.ico',DIST/'favicon.ico')
    (DIST/'robots.txt').write_text('User-agent: *\nAllow: /\nDisallow: /errors/\nDisallow: /healthz\nSitemap: '+BASE_URL+'/sitemap.xml\n',encoding='utf-8')
    from xml.sax.saxutils import escape
    sitemap='<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
    # lastmod : date de dernière modification du fichier source de la page (Bing s'en sert pour savoir quoi revisiter)
    import datetime
    sources={path:filename for filename,path in PAGES.items()}
    def lastmod(path):
        return datetime.datetime.fromtimestamp((SITE/sources[path]).stat().st_mtime,datetime.timezone.utc).strftime('%Y-%m-%d')
    # Chaque URL annonce ses deux langues (et x-default = français), comme les balises hreflang des pages.
    for fr,en in TRANSLATIONS.items():
        alternates=(f'<xhtml:link rel="alternate" hreflang="fr" href="{escape(BASE_URL+fr)}"/>'
                    f'<xhtml:link rel="alternate" hreflang="en" href="{escape(BASE_URL+en)}"/>'
                    f'<xhtml:link rel="alternate" hreflang="x-default" href="{escape(BASE_URL+fr)}"/>')
        for path in (fr,en):
            sitemap+=f'  <url><loc>{escape(BASE_URL + path)}</loc><lastmod>{lastmod(path)}</lastmod>{alternates}</url>\n'
    sitemap+='</urlset>\n'
    (DIST/'sitemap.xml').write_text(sitemap,encoding='utf-8')
    from check_mes_sites import verifier
    from check_langues import verifier_parite
    erreurs=verifier(str(DIST/'index.html'))+verifier(str(DIST/'en'/'index.html'))
    erreurs+=verifier_parite(DIST/'index.html',DIST/'en'/'index.html')
    erreurs+=verifier_parite(DIST/'mentions-legales.html',DIST/'en'/'legal-notice.html')
    erreurs+=verifier_parite(DIST/'confidentialite.html',DIST/'en'/'privacy.html')
    if erreurs:raise SystemExit('\n'.join(erreurs))
    precompress()
    for page in sorted(DIST.glob('*.html'))+sorted(DIST.glob('en/*.html')):
        print(f'{page.relative_to(DIST)}: {page.stat().st_size:,} B ; gzip {(page.parent/(page.name+".gz")).stat().st_size:,} B')
    print(f'Canonical: {BASE_URL}')
    print('Social preview: /og/portfolio.jpg (1200x630)')
    print('Reconstruire le binaire Rust avec docker compose up -d --build')

if __name__ == '__main__':
    main()
