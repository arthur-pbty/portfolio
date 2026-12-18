#!/usr/bin/env python3
"""Vérifie que la page contient le bloc « Mes sites » complet, dans l'ordre, avec le site courant marqué."""
import re
import sys
from html.parser import HTMLParser

COURANT = 'https://portfolio.arthurp.fr'  # à adapter dans chaque dépôt
SITES = ['https://arthurp.fr', 'https://portfolio.arthurp.fr', 'https://regates.arthurp.fr',
         'https://sailstats.arthurp.fr', 'https://devstats.arthurp.fr', 'https://homelab.arthurp.fr', 'https://links.arthurp.fr', 'https://contact.arthurp.fr',
         'https://clock.arthurp.fr', 'https://gant.arthurp.fr', 'https://plugins.arthurp.fr']


class Lecteur(HTMLParser):
    def __init__(self):
        super().__init__()
        self.dans, self.profondeur, self.vus, self.bouton = False, 0, [], False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'a' and a.get('href') == '#mes-sites':
            self.bouton = True
        if tag == 'section' and a.get('id') == 'mes-sites':
            self.dans, self.profondeur = True, 0
        if not self.dans:
            return
        if tag == 'section':
            self.profondeur += 1
        if tag == 'a' and a.get('href', '').startswith('https://'):
            # la page anglaise pointe vers la version /en/ de chaque site
            self.vus.append(re.sub(r'/en/?$', '', a['href'].rstrip('/')))
        if a.get('aria-current') == 'page':
            self.vus.append('COURANT')

    def handle_endtag(self, tag):
        if self.dans and tag == 'section':
            self.profondeur -= 1
            self.dans = self.profondeur > 0


def verifier(chemin: str) -> list[str]:
    l = Lecteur()
    l.feed(open(chemin, encoding='utf-8').read())
    attendu = ['COURANT' if s == COURANT else s for s in SITES]
    erreurs = []
    if l.vus != attendu:
        erreurs.append(f'{chemin} : bloc « Mes sites » {l.vus} au lieu de {attendu}')
    if not l.bouton:
        erreurs.append(f'{chemin} : bouton « Tous mes sites » (href="#mes-sites") absent')
    return erreurs


if __name__ == '__main__':
    erreurs = [e for c in sys.argv[1:] for e in verifier(c)]
    print('\n'.join(erreurs) or 'Mes sites : ok')
    sys.exit(1 if erreurs else 0)
