# Harmonisation des sites arthurp.fr — plan d'implémentation

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Les sept sites publics d'Arthur ont le style du portfolio et le même bloc « Mes sites » ; regates et homelab sont refaits en feuilles façon portfolio ; clock et gestion-sites-static prennent la barre du portfolio.

**Architecture:** Chaque dépôt garde sa copie (approche 1). Le bloc « Mes sites » (HTML, CSS, vérification) est défini une fois ci-dessous et copié à l'identique. Les sites statiques (hub, portfolio, links, contact, clock) le vérifient dans `scripts/build_site.py` ; les sites Rust (regates, homelab) le génèrent avec Maud et le vérifient par `cargo test`.

**Tech Stack:** HTML/CSS statiques + Python (build), Rust axum + maud, Docker distroless.

**Spec:** `docs/superpowers/specs/2026-12-07-harmonisation-sites-design.md` (dépôt portfolio)

## Global Constraints

- Dépôts : `~/Documents/projects/{portfolio,hub,links,contact,clock,regates,homelab-vitrine,gestion-sites-static}`, branche `main`.
- Commits : auteur Arthur Puechberty, configuré en local dans chaque dépôt (`git config user.name` / `user.email`, à recopier depuis regates si absent), **sans** ligne Co-Authored-By. Push GitHub de chaque dépôt après son déploiement (approuvé avec ce plan).
- Ordre du bloc, exact : hub `https://arthurp.fr`, Portfolio `https://portfolio.arthurp.fr`, Régates `https://regates.arthurp.fr`, Homelab `https://homelab.arthurp.fr`, Liens `https://links.arthurp.fr`, Contact `https://contact.arthurp.fr`, Clock `https://clock.arthurp.fr`.
- Le site courant : pas de lien, `aria-current="page"`, mention « vous êtes ici ».
- Couleurs et polices du portfolio : `--canvas #e5e5e1`, `--paper`, `--ink #1e252b`, `--blue #2447d8`, `--coral #f28f70` ; Space Grotesk, DM Sans, DM Mono, embarquées.
- Thème clair seulement pour regates, homelab, gestion-sites-static (retirer tous les `prefers-color-scheme: dark`).
- CSP inchangées : rien chargé depuis un autre domaine.
- Aucune IP, port interne ni version dans les dépôts (le test `depot` de homelab doit rester vert).
- Export PDF du portfolio (`@media print`) : bloc « Mes sites » et bouton « Tous mes sites » masqués.
- Déploiement (images construites sur le PC) :
  ```bash
  docker compose build            # ou docker build -t <image> . pour regates/homelab/gestion
  docker save <image> | gzip -1 | ssh root@pve0 "gunzip | pct exec 200 -- docker load"
  ssh root@pve0 "pct exec 200 -- sh -c 'cd /opt/<dossier> && git pull -q && docker compose up -d --no-build && docker image prune -f'"
  ```
  Images : `arthur-portfolio:local`, `arthur-hub:local`, `arthur-links:local`, `arthur-contact:local`, `arthur-clock:local`, `arthur-regates:local`, `arthur-homelab:local`, `gestion-sites:latest`. Dossiers : `/opt/<nom du dépôt>`.

## Review Focus

1. Téléphone (375 px) : barre du haut avec le bouton « Tous mes sites » qui ne déborde pas ; bloc en une colonne.
2. Export PDF du portfolio : aucune trace du bloc ni du bouton.
3. clock en plein écran : le bloc n'apparaît pas, la page ne défile pas.
4. regates : carte Leaflet, graphique de progression et filtres du tableau marchent toujours après la refonte.
5. homelab : la ligne en direct et les pastilles se mettent à jour (`direct.js`) avec les nouveaux sélecteurs.

## Le bloc « Mes sites » (référence, à copier à l'identique)

HTML (ici vu depuis Portfolio ; sur chaque site, c'est **son** entrée qui devient le `<span aria-current>`) :

```html
<section class="mes-sites" id="mes-sites" aria-labelledby="mes-sites-titre">
  <div class="mes-sites-tete">
    <span class="kicker">A/P — mes sites</span>
    <h2 id="mes-sites-titre">Mes sites<span class="point">.</span></h2>
    <p class="mes-sites-serif">tout ce que j'ai construit, au même endroit.</p>
  </div>
  <ol class="mes-sites-liste">
    <li><a href="https://arthurp.fr"><span class="n">01</span><b>Le hub</b><span>Le point de départ vers tout le reste.</span></a></li>
    <li><span aria-current="page"><span class="n">02</span><b>Portfolio</b><span>Qui je suis : la voile et l'informatique.</span><em>vous êtes ici</em></span></li>
    <li><a href="https://regates.arthurp.fr"><span class="n">03</span><b>Régates</b><span>Tous mes résultats de voile depuis 2018.</span></a></li>
    <li><a href="https://homelab.arthurp.fr"><span class="n">04</span><b>Homelab</b><span>Le serveur que j'ai monté chez moi, en direct.</span></a></li>
    <li><a href="https://links.arthurp.fr"><span class="n">05</span><b>Liens</b><span>Tous mes réseaux sur une page.</span></a></li>
    <li><a href="https://contact.arthurp.fr"><span class="n">06</span><b>Contact</b><span>M'écrire, pour un projet ou un partenariat.</span></a></li>
    <li><a href="https://clock.arthurp.fr"><span class="n">07</span><b>Clock</b><span>Horloge, minuteur et réveil dans le navigateur.</span></a></li>
  </ol>
</section>
```

Bouton de la barre du haut : `<a class="vers-mes-sites" href="#mes-sites">Tous mes sites</a>`.

CSS (ajouté à la fin de la feuille principale de chaque site ; sur un site sans `--paper`/`--canvas`, déclarer ces variables avec les valeurs du portfolio) :

```css
.mes-sites{max-width:1340px;margin:40px auto 0;background:var(--paper);color:var(--ink);padding:48px 55px 40px;position:relative;box-shadow:0 9px 18px #1b263012,0 28px 55px #1b26300d}
.mes-sites::before{content:'';position:absolute;right:0;top:0;background:var(--blue);width:20%;height:7px}
.mes-sites-tete{display:grid;grid-template-columns:auto 1fr;gap:6px 40px;align-items:end;margin-bottom:28px}
.mes-sites-tete .kicker{grid-column:1/-1;font:500 11px var(--mono);text-transform:uppercase;letter-spacing:.18em}
.mes-sites h2{font:700 clamp(44px,5vw,72px)/.9 var(--display);letter-spacing:-.085em;margin:0}
.mes-sites h2 .point{color:var(--coral)}
.mes-sites-serif{font:italic 400 24px Georgia,serif;margin:0 0 6px}
.mes-sites-liste{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));border-top:1px solid var(--ink)}
.mes-sites-liste li>a,.mes-sites-liste li>span{display:grid;grid-template-columns:34px 1fr;gap:2px 10px;padding:16px 14px 18px 0;border-bottom:1px solid #1e252b33;text-decoration:none;color:inherit;height:100%}
.mes-sites-liste .n{grid-row:span 3;font:500 11px var(--mono);color:var(--blue);padding-top:5px}
.mes-sites-liste b{font:700 22px var(--display);letter-spacing:-.05em}
.mes-sites-liste li>a span:last-child,.mes-sites-liste li>span>span:not(.n){font-size:14px;line-height:1.4;color:#505962}
.mes-sites-liste a:hover b,.mes-sites-liste a:focus-visible b{color:var(--blue)}
.mes-sites-liste em{font:500 10px var(--mono);text-transform:uppercase;letter-spacing:.14em;color:var(--coral);font-style:normal}
.vers-mes-sites{font:500 12px var(--mono);text-transform:uppercase;letter-spacing:.08em;text-decoration:none;border:1px solid var(--blue);color:var(--blue);padding:8px 12px;white-space:nowrap}
.vers-mes-sites:hover{background:var(--blue);color:#fff}
@media (max-width:760px){.mes-sites{padding:34px 22px 28px;margin-top:24px}.mes-sites-tete{grid-template-columns:1fr}.vers-mes-sites{padding:6px 8px;font-size:10px}}
@media print{.mes-sites,.vers-mes-sites{display:none!important}}
```

Vérification des sites statiques — `scripts/check_mes_sites.py` (copié à l'identique ; seule `COURANT` change) :

```python
#!/usr/bin/env python3
"""Vérifie que la page contient le bloc « Mes sites » complet, dans l'ordre, avec le site courant marqué."""
import sys
from html.parser import HTMLParser

COURANT = 'https://portfolio.arthurp.fr'  # à adapter dans chaque dépôt
SITES = ['https://arthurp.fr', 'https://portfolio.arthurp.fr', 'https://regates.arthurp.fr',
         'https://homelab.arthurp.fr', 'https://links.arthurp.fr', 'https://contact.arthurp.fr',
         'https://clock.arthurp.fr']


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
            self.vus.append(a['href'].rstrip('/'))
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
```

Dans `build_site.py`, à la fin de `main()` : importer `verifier` depuis `check_mes_sites` (même dossier `scripts/`), et `raise SystemExit(...)` avec les erreurs si `verifier(str(DIST / 'index.html'))` en renvoie.

---

### Task 1: Portfolio — bloc, bouton, liens vers regates et homelab

**Files:**
- Create: `portfolio/scripts/check_mes_sites.py` (`COURANT = 'https://portfolio.arthurp.fr'`)
- Modify: `portfolio/site/index.html` (barre du haut, bloc avant `<footer class="website-footer">`, lien palmarès, « Mon homelab »)
- Modify: `portfolio/site/site.css` (CSS du bloc)
- Modify: `portfolio/scripts/build_site.py` (appel de `verifier` à la fin de `main()`)

**Interfaces:**
- Produces: les trois artefacts de référence ci-dessus, copiés tels quels par les tâches 2 à 5.

- [ ] **Step 1: Créer `scripts/check_mes_sites.py` et le lancer sur la page actuelle**

Run: `cd ~/Documents/projects/portfolio && python3 scripts/check_mes_sites.py site/index.html`
Expected: FAIL, exit 1, « bloc « Mes sites » [] au lieu de [...] » et « bouton … absent ».

- [ ] **Step 2: Ajouter le bloc et le bouton**

Bouton dans `.topbar`, juste avant « Exporter PDF ». Bloc juste avant `<footer class="website-footer">`, avec l'entrée Portfolio en `aria-current`. CSS à la fin de `site.css`.

- [ ] **Step 3: Liens dans le contenu**

- Palmarès : le lien « Voir l'historique des régates ↗ » pointe vers `https://regates.arthurp.fr` (même onglet, sans `target="_blank"`) ; garder un lien `FFVoile ↗` vers `https://regates.ffvoile.fr/profil/1443697B/` juste à côté.
- Informatique, « Mon homelab » : le titre devient un lien vers `https://homelab.arthurp.fr`.

- [ ] **Step 4: Relancer la vérification**

Run: `python3 scripts/check_mes_sites.py site/index.html`
Expected: `Mes sites : ok`, exit 0.

- [ ] **Step 5: Construire**

Run: `docker compose build 2>&1 | tail -5`
Expected: build réussi (la vérification de `build_site.py` passe).

- [ ] **Step 6: Contrôle visuel**

`docker run --rm -p 18081:8080 arthur-portfolio:local`, ouvrir `http://localhost:18081` à 1280 px et 375 px : bouton dans la barre, bloc avant le pied de page, liens régates/homelab. Émulation print : ni bloc ni bouton.

- [ ] **Step 7: Commit, déploiement, push**

Commit « Bloc « Mes sites », bouton « Tous mes sites », liens vers regates et homelab ». Déploiement (`/opt/portfolio`, garder son `compose.override.yaml`), `curl -s https://portfolio.arthurp.fr | grep -c mes-sites` ≥ 1, `git push`.

### Task 2: Hub — bloc, bouton, cartes Régates et Homelab

**Files:**
- Create: `hub/scripts/check_mes_sites.py` (`COURANT = 'https://arthurp.fr'`)
- Modify: `hub/site/index.html`, `hub/site/site.css`, `hub/scripts/build_site.py`

**Interfaces:**
- Consumes: bloc, CSS et script de la tâche 1, à l'identique.

- [ ] **Step 1:** copier le script, `python3 scripts/check_mes_sites.py site/index.html` → FAIL.
- [ ] **Step 2:** bouton dans la barre du haut (à droite du menu), bloc avant le pied de page (entrée hub en `aria-current`), CSS.
- [ ] **Step 3:** section `#sites` : cartes Régates et Homelab sur le modèle des cartes existantes (même balisage, mêmes classes), dans l'ordre du bloc. Section `#homelab` : lien « Voir le homelab en direct ↗ » vers `https://homelab.arthurp.fr`.
- [ ] **Step 4:** vérification → `Mes sites : ok`.
- [ ] **Step 5:** `docker compose build` réussi ; contrôle visuel 1280 px et 375 px.
- [ ] **Step 6:** commit « Bloc « Mes sites », cartes Régates et Homelab », déploiement `/opt/hub`, `curl -s https://arthurp.fr | grep -c homelab.arthurp.fr` ≥ 1, push.

### Task 3: Links — bloc, bouton, liens Régates et Homelab

**Files:**
- Create: `links/scripts/check_mes_sites.py` (`COURANT = 'https://links.arthurp.fr'`)
- Modify: `links/site/index.html`, `links/site/site.css`, `links/scripts/build_site.py`

- [ ] **Step 1:** script copié → FAIL.
- [ ] **Step 2:** bouton, bloc, CSS.
- [ ] **Step 3:** section `#voile` : lien « Mes régates » vers `https://regates.arthurp.fr` avant le lien FFVoile, même style. Section `#projets` : lien « Mon homelab » vers `https://homelab.arthurp.fr`, même style.
- [ ] **Step 4:** vérification → ok.
- [ ] **Step 5:** build + contrôle visuel.
- [ ] **Step 6:** commit, déploiement `/opt/links`, push.

### Task 4: Contact — bloc et bouton

**Files:**
- Create: `contact/scripts/check_mes_sites.py` (`COURANT = 'https://contact.arthurp.fr'`)
- Modify: `contact/site/index.html`, `contact/site/site.css`, `contact/scripts/build_site.py`

- [ ] **Step 1:** script copié → FAIL.
- [ ] **Step 2:** bouton, bloc, CSS. Le formulaire et son JavaScript ne changent pas.
- [ ] **Step 3:** vérification → ok ; build ; contrôle visuel (aucun envoi réel du formulaire).
- [ ] **Step 4:** commit, déploiement `/opt/contact`, push.

### Task 5: Clock — logo du portfolio, bloc sous l'horloge

**Files:**
- Create: `clock/scripts/check_mes_sites.py` (`COURANT = 'https://clock.arthurp.fr'`)
- Modify: `clock/site/index.html`, la feuille de `clock/site/css/` qui porte `.topbar`, `clock/scripts/build_site.py`

- [ ] **Step 1:** script copié → FAIL.
- [ ] **Step 2:** dans `.topbar`, remplacer « CLOCK. » par le logo du portfolio `ARTHUR <span>PUECHBERTY.</span>` (lien vers `https://arthurp.fr`) suivi de `/ Clock`. Les thèmes d'horloge restent inchangés.
- [ ] **Step 3:** bloc après la surface de l'horloge (avant le pied de page), bouton dans la barre. Si la page est verrouillée en hauteur, autoriser le défilement vertical **hors** plein écran seulement ; en plein écran : `.mes-sites,.vers-mes-sites{display:none}`.
- [ ] **Step 4:** vérification → ok ; build ; contrôle : horloge, minuteur, réveil, plein écran, thèmes.
- [ ] **Step 5:** commit, déploiement `/opt/clock`, push.

### Task 6: Regates — refonte en feuilles façon portfolio

**Files:**
- Create: `regates/src/pages/mes_sites.rs`
- Modify: `regates/src/pages/composants.rs` (`gabarit`, barre du haut), `regates/src/pages/accueil.rs`, `regates/src/pages/regate.rs`, `regates/src/pages/mod.rs`, `regates/assets/css/site.css`
- Test: `regates/tests/mes_sites.rs`

**Interfaces:**
- Produces: `pub fn mes_sites(courant: &str) -> maud::Markup` et `pub const SITES: [(&str, &str, &str); 7]` (url, nom, phrase) dans `pages::mes_sites` ; `gabarit` l'insère avant le pied de page légal.

- [ ] **Step 1: Test qui échoue**

`tests/mes_sites.rs` rend la page d'accueil comme l'aperçu de `examples/` le fait, puis vérifie : les sept URL dans l'ordre, `https://regates.arthurp.fr` remplacé par un élément `aria-current="page"` ; `href="#mes-sites"` présent ; `prefers-color-scheme` absent de `assets/css/site.css`.
Run: `cargo test --test mes_sites` → FAIL.

- [ ] **Step 2:** `mes_sites.rs` et intégration au gabarit (HTML identique à la référence).

- [ ] **Step 3: Refonte de la mise en page**

- Barre du haut du portfolio : logo « ARTHUR PUECHBERTY. » vers `https://portfolio.arthurp.fr`, puis `/ Régates`, menu des sections, bouton « Tous mes sites ».
- Fond `--canvas` ; chaque section devient une `.sheet` avec « A/P — 0N » en haut à droite et une `page-meta` en bas (« RÉGATES / <section> … 0N — 0T »).
- Couverture : « RÉ-<br>GATES. » façon `cover-title` (deuxième ligne en bleu), phrase italique Georgia « toutes mes courses depuis 2018 », description actuelle avec l'étoile corail, photo à droite inclinée avec bordure blanche (`cover-photo-sail`), pastille ronde jaune « VOILE + 2018 ».
- Fonds : chiffres en menthe, meilleurs résultats en papier, progression en brume, toutes les régates en papier, partenaires en jaune pâle.
- Retirer toutes les règles `prefers-color-scheme: dark`.
- Page d'une régate (`regate.rs`) : même barre, une seule `.sheet`.

- [ ] **Step 4:** `cargo test` (tous verts).
- [ ] **Step 5:** aperçu (`examples/`) à 1280 px et 375 px : carte, graphique, filtres, page d'une régate.
- [ ] **Step 6:** commit « Refonte façon portfolio, bloc « Mes sites », thème clair », `docker build -t arthur-regates:local .`, déploiement `/opt/regates`, `https://regates.arthurp.fr/healthz` → `ok …`, push.

### Task 7: Homelab — refonte en feuilles façon portfolio

**Files:**
- Create: `homelab-vitrine/src/pages/mes_sites.rs` (même interface que la tâche 6)
- Modify: `homelab-vitrine/src/pages/mod.rs`, `homelab-vitrine/src/pages/schema.rs` (couleurs claires seulement), `homelab-vitrine/assets/css/site.css`, `homelab-vitrine/assets/js/direct.js` (si sélecteurs changés)
- Test: `homelab-vitrine/tests/pages.rs` (nouveau test `mes_sites_complet`)

- [ ] **Step 1:** test `mes_sites_complet` (mêmes assertions que la tâche 6, `https://homelab.arthurp.fr` courant) → FAIL.
- [ ] **Step 2:** `mes_sites.rs`, intégration dans `gabarit`. La section « Mes sites, hébergés ici » reste.
- [ ] **Step 3:** refonte comme la tâche 6 : couverture « MON<br>HOMELAB. », phrase italique « un serveur, fait maison », ligne en direct sous la description, pastille jaune « 20 SERVICES » ; feuilles : chiffres (menthe), c'est quoi (papier), schéma (brume), matériel (papier), services (papier), surveillance (menthe, seulement si Kuma), sites (jaune pâle), coulisses (brume) ; retirer le sombre.
- [ ] **Step 4:** `cargo test` vert (dont `depot`).
- [ ] **Step 5:** aperçu `examples/apercu.rs` avec et sans `SANS_DIRECT` / `AVEC_KUMA`, 1280 px et 375 px ; `direct.js` met à jour la ligne en direct.
- [ ] **Step 6:** commit, `docker build -t arthur-homelab:local .`, déploiement `/opt/homelab-vitrine`, `/etat.json` commence par `{"allumes"`, push.

### Task 8: gestion-sites-static — thème clair et barre du portfolio

**Files:**
- Modify: `gestion-sites-static/assets/app.css`, `assets/login.html`, `assets/admin.html`, `assets/app.js` (si bascule de thème)
- Test: module de test dans `gestion-sites-static/src/main.rs` (`#[cfg(test)]`)

- [ ] **Step 1:** test : `include_str!("../assets/app.css")` ne contient ni `prefers-color-scheme: dark` ni `data-theme=dark` ; `login.html` contient `PUECHBERTY.` et `href="https://arthurp.fr"`. `cargo test` → FAIL.
- [ ] **Step 2:** retirer le thème sombre (règles et bascule éventuelle) ; barre façon portfolio (« ARTHUR PUECHBERTY. » + « / Sites », lien « ← arthurp.fr ») sur la connexion et l'admin ; fond `--canvas`, carte de connexion `--paper` avec la barre bleue en haut à droite.
- [ ] **Step 3:** `cargo test` vert ; aperçu local de la page de connexion (sans connexion réelle).
- [ ] **Step 4:** commit, `docker build -t gestion-sites:latest .`, déploiement `/opt/gestion-sites-static`, `https://sites.arthurp.fr` → 200, push.

### Task 9: Vérification d'ensemble

- [ ] **Step 1:** pour chaque URL du bloc, télécharger la page et la passer à `verifier` avec le bon `COURANT` → ok pour les sept.
- [ ] **Step 2:** parcours dans le navigateur à 1280 px puis 375 px : depuis le hub, aller sur chaque site par le bloc et revenir ; barre et feuilles cohérentes.
- [ ] **Step 3:** proposer à Arthur la mise à jour des notes (fiches des huit sites, procédure de mise à jour par image construite sur le PC).
