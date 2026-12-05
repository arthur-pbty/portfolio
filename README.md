# Portfolio Arthur — serveur Rust

Portfolio Voile & Informatique au style magazine, servi par **un unique binaire Rust** derrière Caddy. Les animations, la visionneuse photo, les partenaires, le favicon et les pages légales sont conservés.

## Pourquoi cette architecture ?

- **Axum** pour un petit serveur HTTP asynchrone.
- **`include_dir`** : HTML, CSS, JavaScript, favicon et photos inclus **à la compilation** dans le binaire. Pas de dossier public à synchroniser en production.
- HTML compacté, CSS compacté, JS compacté de façon conservatrice, et fichiers **Brotli + Gzip précompressés** (le serveur sert la variante acceptée par le navigateur).
- Assets CSS/JS **versionnés avec une empreinte SHA-256** : cache long `immutable` ; HTML toujours revalidé avec `ETag`.
- Pas de compte utilisateur, base de données, formulaire, publicité ni système de statistiques.
- **CSP**, en-têtes de sécurité, pas de listing des dossiers, pas de révélation du chemin disque et liaison locale par défaut.
- Le chiffrement HTTPS et le nom de domaine sont gérés par **Caddy**, pas par Rust.

## Arborescence

```text
arthur_portfolio_rust/
├── Cargo.toml
├── src/main.rs                 # Serveur Rust
├── site/                       # FICHIERS ÉDITABLES
│   ├── index.html
│   ├── mentions-legales.html
│   ├── confidentialite.html
│   ├── site.css
│   ├── legal.css
│   ├── app.js
│   ├── favicon.ico
│   ├── photos/                  # Ajoute tes JPG ici
│   └── logos/                   # Ajoute starvoiles.png / duna.png ici
├── scripts/build_site.py       # Préparation de dist/, optimisation images
├── dist/                       # VERSION OPTIMISÉE, DÉJÀ FOURNIE
├── Dockerfile
├── compose.yaml
└── deploy/
    ├── Caddyfile.example
    └── arthur-portfolio.service
```

## Option A — Docker (le plus simple)

Sur une machine disposant de Docker + Compose :

```bash
unzip arthur_portfolio_rust.zip
cd arthur_portfolio_rust
docker compose up -d --build
curl -I http://127.0.0.1:8080/
curl http://127.0.0.1:8080/healthz
```

Le `compose.yaml` publie le port `8080:8080` pour permettre l'accès depuis ton réseau local et ton LXC Caddy. **Restreins l'accès au port 8080 à ton LAN / au LXC Caddy avec le pare-feu.** Tu peux utiliser `"127.0.0.1:8080:8080"` à la place si Caddy tourne sur la même machine.

**Ne redirige pas directement le port 8080 depuis Internet.** Le port public doit être uniquement le HTTPS du reverse proxy.

## Option B — LXC Debian ou Arch Linux, sans Docker

Installe une version récente de Rust (`rustup`), puis compile sur le serveur cible :

```bash
cd arthur_portfolio_rust
cargo build --release
BIND_ADDR=127.0.0.1:8080 ./target/release/arthur-portfolio
```

Sur la même machine, accède à `http://127.0.0.1:8080/` puis mets Caddy devant.

Pour en faire un service systemd :

```bash
sudo useradd --system --no-create-home --shell /usr/sbin/nologin portfolio
sudo install -d /opt/arthur-portfolio
sudo install -m 755 target/release/arthur-portfolio /opt/arthur-portfolio/arthur-portfolio
sudo install -m 644 deploy/arthur-portfolio.service /etc/systemd/system/arthur-portfolio.service
sudo systemctl daemon-reload
sudo systemctl enable --now arthur-portfolio
sudo systemctl status arthur-portfolio
```

Si Caddy tourne dans un autre LXC, modifie `Environment=BIND_ADDR=0.0.0.0:8080` dans l'unité **et filtre l'accès au port**. Utilise une IP privée pour la liaison Caddy → serveur.

## Configuration Caddy

Exemple si Rust et Caddy tournent sur la même machine :

```caddyfile
portfolio.arthurp.fr {
    encode zstd gzip
    reverse_proxy 127.0.0.1:8080
}
```

Si tu souhaites remplacer le site racine `arthurp.fr`, change le domaine dans Caddy et vérifie qu'il n'est pas déjà utilisé. Si Caddy est sur un autre LXC, remplace `127.0.0.1` par l'**IP privée** du serveur Rust (pas son IP publique). Le HTTPS est délivré par Caddy avec ton DNS OVH.

## URLs publiques et redirections

Le serveur Rust ne sert les trois pages HTML que sous les adresses suivantes :

- `/` — accueil
- `/mentions-legales` — mentions légales
- `/confidentialite` — politique de confidentialité

Les anciennes URLs `/index.html`, `/mentions-legales.html` et `/confidentialite.html` sont redirigées avec un code **308** vers les URL ci-dessus. Les deux versions terminées par un slash des pages légales sont également redirigées. Les fichiers d'assets (`/assets/...`), le favicon, les photos et les logos restent accessibles sur leurs chemins habituels. Le sitemap est généré avec ces URL propres.

Le lien FFVoile figure maintenant avec Instagram, GitHub et tes autres liens dans la page Contact, et non plus dans le pied de page légal.

Après une modification, il faut reconstruire le site et le binaire : les fichiers sont embarqués à la compilation.

```bash
python3 scripts/build_site.py
docker compose up -d --build
```

Vérifier les routes :

```bash
curl -I http://127.0.0.1:8080/
curl -I http://127.0.0.1:8080/mentions-legales
curl -I http://127.0.0.1:8080/confidentialite
curl -I http://127.0.0.1:8080/index.html   # 308 vers /
```

## Ajouter tes vraies photos et les logos

Dépose tes fichiers dans `site/photos/` et `site/logos/` :

- `site/photos/01-couverture-voile.jpg`
- `site/photos/02-couverture-informatique.jpg`
- `site/photos/03-voile-action.jpg`
- `site/photos/04-homelab.jpg`
- `site/logos/starvoiles.png`
- `site/logos/duna.png`
- `site/favicon.ico` (remplace le favicon provisoire)

Si les fichiers n'existent pas, le site affiche les illustrations et les noms prévus, comme auparavant.

Pour régénérer les ressources optimisées :

```bash
python3 -m pip install -r requirements-build.txt
python3 scripts/build_site.py
cargo build --release  # ou : docker compose up -d --build
```

Le script **conserve les originaux** dans `site/`, redimensionne les grandes photos (2 100 px maximum), applique une compression JPEG adaptée au web et retire les métadonnées EXIF des JPG traités. Les logos sont optimisés sans les déformer. Le binaire est reconstruit pour embarquer les nouvelles ressources.

Le script tourne sans dépendances Python supplémentaires (copie des images, compression gzip) mais `Pillow` et `brotli` sont recommandés pour l'optimisation complète. Si la commande `terser` est disponible au moment de la construction, le JS est également minifié avec un parseur ; sinon le compactage conservateur est utilisé. Node.js n'est **jamais** requis par le serveur en production.

Pour publier sur un sous-domaine, régénère aussi le sitemap : `SITE_URL=https://portfolio.arthurp.fr python3 scripts/build_site.py`.

## Modifier textes, couleurs, liens et animations

- Textes et HTML : `site/index.html`.
- Couleurs et styles : `site/site.css` (variables `--blue`, `--coral`, `--mint`, etc.).
- Animations, galerie agrandie : `site/app.js`.
- Pages légales : `site/mentions-legales.html` et `site/confidentialite.html`.

Ne modifie **pas** directement les fichiers dans `dist/` : ils sont régénérés.

## Vérifier la compression et le cache

```bash
curl -I http://127.0.0.1:8080/
curl -I -H 'Accept-Encoding: br' http://127.0.0.1:8080/
curl -I -H 'Accept-Encoding: gzip' http://127.0.0.1:8080/
```

Les réponses devraient afficher `Content-Encoding: br` ou `gzip` si disponible, `ETag` et `Vary: Accept-Encoding`. Les fichiers `assets/*.css` et `assets/*.js` ont un cache long, mais les pages HTML sont revalidées.

Le point de contrôle `GET /healthz` retourne `ok`.

## Confidentialité et limites

- Le nom de domaine est chez OVH, mais **OVH n'héberge pas ton site**. Les mentions légales continuent d'indiquer l'auto-hébergement ; fais-les vérifier juridiquement avant publication si tu veux protéger ton adresse personnelle et envisages des partenariats commerciaux.
- Les polices sont toujours chargées depuis Google Fonts comme dans la maquette précédente. En cas de besoin de confidentialité stricte, remplace-les par une police locale **dont tu as les droits** (fichiers non fournis ici).
- Le serveur Rust ne fait **aucun journal d'accès détaillé** par défaut, mais Caddy peut en enregistrer, en fonction de sa configuration.
- Les enregistrements DNS pointant directement sur ton domicile peuvent rendre ton **adresse IP publique** visible. L'adresse postale ne figure pas dans le site, mais ce sont deux sujets distincts.
- Les en-têtes CSP n'autorisent pas les scripts inline : pour ajouter d'autres interactions, modifie `site/app.js`.
- Pour un hébergement public, garde Rust et les crates à jour et effectue un audit des dépendances (`cargo audit`, si installé).

## Vérifications

La génération HTML/CSS/JS et la compression Gzip/Brotli ont été vérifiées, ainsi que les interactions visuelles au navigateur sur ordinateur et mobile. **La compilation Rust n'a pas pu être exécutée dans l'environnement de création** (Cargo indisponible) : exécute `cargo build --release` ou `docker compose up -d --build` sur ta machine avant déploiement public.

## Pages d'erreur personnalisées — version magazine

Le portfolio possède maintenant les pages **403, 404, 405, 500 et 503**, assorties au site (illustrations géométriques inspirées de la voile, grands titres, bleu et couleurs secondaires, transitions légères et mode animations réduites). Elles ne sont **pas** des pages publiques indexables : elles sont renvoyées automatiquement avec le **vrai code HTTP**, `Cache-Control: no-store` et `X-Robots-Tag: noindex, nofollow`.

- `404` : URL inexistante, affichage automatique.
- `403` : chemin interne protégé (par exemple `/.env` ou `/errors/500.html`).
- `405` : méthode HTTP interdite sur le site, avec `Allow: GET, HEAD`.
- `500` : page prévue pour une erreur interne, par exemple si une page principale essentielle manque du binaire. **Elle ne capte pas les crashs de processus** : si Rust est arrêté, c'est Caddy qui doit répondre.
- `503` : maintenance volontaire, activable avec `MAINTENANCE_MODE=1` dans l'environnement du conteneur. Les ressources de style restent disponibles. Une réponse 503 contient aussi `Retry-After: 120`.

**Test rapide après reconstruction :**

```bash
# Sur la machine qui exécute Docker
curl -I http://localhost:8080/cette-page-nexiste-pas  # 404
curl -I http://localhost:8080/.env                      # 403
curl -i -X POST http://localhost:8080/                 # 405
```

Pour tester temporairement la maintenance, ajoute `MAINTENANCE_MODE: "1"` dans `environment:` de `compose.yaml`, puis `docker compose up -d --force-recreate`. La page d'accueil répond alors `503`. **Retire cette variable et recrée le conteneur** après le test. La route `/healthz` reste accessible comme contrôle de vie du processus.

### Afficher le même style si Rust ou Docker est arrêté (erreur Caddy 502/503)

Une panne du serveur Rust n'est pas traitable par Rust lui-même. Le dossier `deploy/caddy-error-fallback/` contient donc deux pages **autonomes** (`502.html` et `503.html`) : leur CSS est embarqué et elles ne dépendent pas du conteneur pour s'afficher.

1. Sur **la machine / le LXC qui exécute Caddy**, crée `/srv/arthur-portfolio-errors/` et copies-y les fichiers `502.html` et `503.html`. Ils doivent être lisibles par le service Caddy.
2. Adapte la configuration de ton hôte Caddy en suivant `deploy/Caddyfile.with-errors.example`. Si Rust est dans un autre LXC, remplace `127.0.0.1:8080` par son IP privée. Cela **n'expose pas** l'adresse postale personnelle et ne change pas les informations DNS.
3. Valide et recharge la configuration Caddy. Pour vérifier, coupe temporairement le conteneur Rust puis ouvre le site via son nom de domaine. Caddy doit servir la page 502 avec le **statut 502**, et non `200`.

Ces fichiers statiques ne doivent pas être servis par le conteneur Rust pour le cas d'une panne complète. D'après la documentation Caddy, `handle_errors` peut servir une page statique en conservant le code HTTP d'origine.

### Fichiers à personnaliser

- `site/errors/*.html` : textes des cinq pages.
- `site/error.css` : mise en page commune, palette et animations.
- `deploy/caddy-error-fallback/*.html` : versions autonomes pour Caddy. Si tu modifies `site/error.css`, **mets aussi à jour leur CSS intégré** pour garder la même charte.

Pour reconstruire :

```bash
python3 scripts/build_site.py
# Puis relancer le binaire Rust, car il embarque le contenu de dist/
docker compose up -d --build
```

Les URL propres `/`, `/mentions-legales` et `/confidentialite` sont conservées. Les pages d'erreur internes sous `/errors/` ne sont pas exposées comme URL publiques.

---

# Optimisations Lighthouse, référencement et partage (édition suivante)

## Étape 1 — Choisir ton URL publique exacte

**Important :** j'ai choisi `https://portfolio.arthurp.fr` comme **exemple**, puisque `arthurp.fr` héberge déjà d'autres projets. Avant la mise en production, modifie `site-settings.json` :

```json
{"site_url": "https://portfolio.arthurp.fr"}
```

Si tu publies finalement le portfolio directement sur `https://arthurp.fr`, mets cette valeur à la place. Le serveur HTTPS doit répondre sur le domaine que tu indiques. **Ne mets jamais `localhost` dans les balises de partage.** L'URL sert aux `canonical`, Open Graph, Twitter/X, sitemap.xml et robots.txt.

Alternative temporaire :

```bash
SITE_URL=https://portfolio.arthurp.fr python3 scripts/build_site.py
```

## Étape 2 — Reconstruire et publier

Tu peux remplacer ton ancien projet complet par celui-ci, en conservant **tes propres fichiers** `site/photos/`, `site/logos/` et `site/favicon.ico` si tu les as déjà personnalisés. Attention : ne remplace pas ces originaux par les fichiers présents dans cette archive sans sauvegarde.

```bash
python3 -m pip install -r requirements-build.txt
python3 scripts/build_site.py
python3 scripts/check_lighthouse_ready.py
docker compose up -d --build
```

Les fichiers `dist/` préconstruits sont également fournis. À chaque changement de photo, favicon, CSS, URL ou texte, lance `scripts/build_site.py` puis reconstruis l'image Docker, car Rust embarque les ressources dans son exécutable.

Tu peux utiliser l'exemple `deploy/Caddyfile.lighthouse.example` dans ton reverse proxy Caddy. Tu as précédemment ouvert `8080:8080` dans Compose : conserve cette configuration si Caddy est sur une autre VM/LXC, mais **restreins ce port au LAN avec le pare-feu**. Le port public doit rester HTTPS via Caddy.

## Ce qui est inclus

**Performance :** HTML/CSS/JS compactés, fichiers précompressés Brotli/Gzip, ETag et cache fort pour CSS/JS versionnés ; dimensions des images, variantes WebP pour les vraies photos, priorité élevée pour la couverture, chargement différé des images hors écran et exclusion des images manquantes pour éviter les réponses 404. Les photos de démonstration restent remplacées par les illustrations graphiques intégrées en attendant tes propres images.

**Accessibilité :** langue française, hiérarchie de titres, lien « Aller au contenu », balises ARIA de la visionneuse, focus clavier et mode « réduire les animations ». Les aides automatiques ne remplacent pas des tests manuels de contraste et de navigation au clavier.

**Best Practices :** ressources servies par Rust, sans dépendance JS externe, en-têtes HTTP de sécurité, aucune erreur 404 de photo factice, HTTPS via Caddy. Les polices Google sont conservées pour respecter ton esthétique magazine ; c'est un choix visuel qui peut coûter un peu de performance et constitue une requête vers un service tiers. Si tu privilégies les scores/une politique de confidentialité plus stricte au détriment d'une petite différence typographique, utilise `USE_REMOTE_FONTS=0 python3 scripts/build_site.py`.

**SEO :** titres et descriptions, canonical absolus, `lang="fr"`, structure JSON-LD `Person`/`WebSite`/`WebPage`, robots.txt, sitemap.xml contenant les trois URL propres, liens existants vers Instagram, FFVoile, GitHub et projets.

**Aperçu des liens :** image sociale originale `dist/og/portfolio.jpg` (1200 × 630 px, 66 Ko environ), métadonnées Open Graph, Twitter/X et URL absolue HTTPS. Cela fonctionne sur les services qui prennent en charge ces métadonnées comme Discord, WhatsApp, Facebook et LinkedIn. Le rendu exact dépend de chaque plateforme et des caches de prévisualisation. Le contenu n'invente ni photo personnelle ni logo de sponsor.

## Personnaliser l'image qui s'affiche lors du partage

L'image par défaut est une composition éditoriale ivoire/bleu avec un voilier et du code, assortie au site.

Pour utiliser **ta vraie photo** plus tard, place un fichier JPEG nommé `og-cover.jpg` dans `site/` (idéalement 1200 × 630 px). Le script l'utilisera pour créer `dist/og/portfolio.jpg` au bon format, sans données EXIF. Cette image est **indépendante des quatre photos** de la galerie. Pour publier :

```bash
python3 scripts/build_site.py
docker compose up -d --build
```

Vérifie ensuite l'URL publique : `https://portfolio.arthurp.fr/og/portfolio.jpg`. Les plateformes sociales peuvent mettre les aperçus en cache ; le changement n'est pas forcément immédiat.

## Ajouter de vraies photos

Dépose des JPEG dans `site/photos/` : `01-couverture-voile.jpg`, `02-couverture-informatique.jpg`, `03-voile-action.jpg`, `04-homelab.jpg`. Les fichiers sont convertis en variantes WebP adaptées aux écrans, avec une version JPEG optimisée pour le zoom et les métadonnées EXIF supprimées. S'ils sont absents, les illustrations d'origine restent visibles et le navigateur n'essaie pas de télécharger ces fichiers manquants.

## Adresses à vérifier après mise en ligne

```text
https://portfolio.arthurp.fr/
https://portfolio.arthurp.fr/mentions-legales
https://portfolio.arthurp.fr/confidentialite
https://portfolio.arthurp.fr/robots.txt
https://portfolio.arthurp.fr/sitemap.xml
https://portfolio.arthurp.fr/og/portfolio.jpg
https://portfolio.arthurp.fr/favicon.ico
```

Remplace le domaine par le tien si nécessaire. Puis soumets `sitemap.xml` dans **Google Search Console** une fois le site accessible au public. Pour mesurer : lance Lighthouse dans Chrome DevTools et teste surtout **mobile** ; la latence de ton homelab, ton réseau, les images réelles et les polices peuvent modifier les quatre scores.

**Un score 100/100 ne peut pas être garanti sans une mesure sur ton domaine public.** Le contrôle livré avec le projet vérifie la préparation, pas un score réel.

## Confidentialité et publication

N'indique pas d'adresse postale personnelle dans l'image OG, les métadonnées ou le JSON-LD. L'auto-hébergement ne masque pas l'IP publique du domicile si les DNS pointent directement vers celui-ci. Les mentions légales doivent être examinées avant de mettre le site en ligne, compte tenu des projets de sponsoring.
