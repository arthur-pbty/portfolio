#!/usr/bin/env python3
"""Vérifie qu'une page et sa traduction gardent la même structure de liens et de langue.

- mêmes liens externes (https://, mailto:), dans le même ordre (le sujet d'un mailto peut être traduit,
  et la page anglaise pointe vers la version /en/ de mes autres sites) ;
- dans la page anglaise, tout lien vers un de mes sites (*.arthurp.fr) mène à sa version /en/ ;
- chaque page a un lien vers l'autre langue (hreflang) et les balises <link rel="alternate"> des deux langues ;
- <html lang> correspond à la langue de la page.
Si on ajoute un réseau ou un site d'un seul côté, la génération échoue.
"""
import re
import sys
from html.parser import HTMLParser
from pathlib import Path


MES_SITES = re.compile(r'^https://(?:[a-z0-9-]+\.)?arthurp\.fr(?:/|$)')


def sans_en(url: str) -> str:
    """https://hub.arthurp.fr/en/x -> https://hub.arthurp.fr/x, pour comparer les deux langues."""
    return re.sub(r'^(https://(?:[a-z0-9-]+\.)?arthurp\.fr)/en(?=/|$)', r'\1', url).rstrip('/')


class Lecteur(HTMLParser):
    def __init__(self):
        super().__init__()
        self.lang, self.liens, self.bruts, self.alternates, self.vers = None, [], [], set(), set()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'html':
            self.lang = a.get('lang')
        if tag == 'link' and a.get('rel') == 'alternate' and a.get('hreflang'):
            self.alternates.add(a['hreflang'])
        if tag == 'a':
            href = a.get('href', '')
            if a.get('hreflang'):
                self.vers.add(a['hreflang'])
            if href.startswith(('https://', 'mailto:')):
                self.bruts.append(href)
                self.liens.append(sans_en(href.split('?')[0]))


def lire(chemin: Path) -> Lecteur:
    l = Lecteur()
    l.feed(Path(chemin).read_text(encoding='utf-8'))
    return l


def verifier_parite(fr: Path, en: Path) -> list[str]:
    a, b = lire(fr), lire(en)
    erreurs = []
    if a.liens != b.liens:
        manquants = [x for x in a.liens if x not in b.liens]
        en_trop = [x for x in b.liens if x not in a.liens]
        erreurs.append(f'{en} : liens différents de {fr} (absents : {manquants}, en plus : {en_trop}, ou ordre différent)')
    for href in b.bruts:
        if MES_SITES.match(href) and not re.match(r'^https://[^/]+/en(/|$)', href):
            erreurs.append(f'{en} : lien vers la version française d\'un de mes sites : {href}')
    for page, lang, autre in ((a, 'fr', 'en'), (b, 'en', 'fr')):
        nom = fr if lang == 'fr' else en
        if page.lang != lang:
            erreurs.append(f'{nom} : <html lang="{page.lang}"> au lieu de "{lang}"')
        if not {'fr', 'en', 'x-default'} <= page.alternates:
            erreurs.append(f'{nom} : balises hreflang incomplètes {sorted(page.alternates)}')
        if autre not in page.vers:
            erreurs.append(f'{nom} : pas de lien vers la version {autre} (hreflang="{autre}")')
    return erreurs


if __name__ == '__main__':
    erreurs = verifier_parite(Path(sys.argv[1]), Path(sys.argv[2]))
    print('\n'.join(erreurs) or 'Langues : ok')
    sys.exit(1 if erreurs else 0)
