# Portfolio

[portfolio.arthurp.fr](https://portfolio.arthurp.fr) : le portfolio d'Arthur Puechberty, voile et informatique, au style magazine. Un seul binaire Rust sert tout le site.

## Fonctionnalités

- Page d'accueil magazine : parcours en voile, projets informatiques, partenaires, galerie photo avec visionneuse, contact.
- Bloc « Mes sites » commun à tous les sites.
- Pages Mentions légales et Confidentialité, pages d'erreur 403, 404, 405, 500 et 503 renvoyées avec le vrai code HTTP (`noindex`, `no-store`).
- Photos redimensionnées, converties en WebP et débarrassées des métadonnées EXIF au moment du build.
- Données structurées (JSON-LD `Person`, `WebSite`), sitemap, robots.txt et image de partage 1200×630.

## Langues

Le français est à la racine, l'anglais sous `/en/` (`/en/`, `/en/legal-notice`, `/en/privacy`). Chaque page indique ses deux versions (`hreflang` fr, en et x-default), envoie l'en-tête `Content-Language` et propose un bouton FR/EN. Un bandeau suggère l'autre langue selon la langue du navigateur, sans redirection automatique ; sa fermeture est gardée dans le stockage local (`lang-hint-dismissed`). Les pages anglaises pointent vers la version anglaise des autres sites.

## Organisation

- `site/` : les sources éditables (HTML, CSS, JavaScript, photos, logos) ; `site/en/` pour l'anglais, `site/errors/` pour les pages d'erreur.
- `site-settings.json` : adresse publique et réglages de l'image de partage. Une photo `site/og-cover.jpg` remplace l'illustration par défaut.
- `scripts/build_site.py` : génère `dist/` (minification, assets versionnés, photos optimisées, image de partage, sitemap bilingue, précompression gzip et Brotli) et lance `check_mes_sites.py` et `check_langues.py`. `USE_REMOTE_FONTS=0` remplace Google Fonts par les polices locales.
- `scripts/check_site.py`, `scripts/check_lighthouse_ready.py` : contrôles du site généré (liens, métadonnées, préparation Lighthouse).
- `src/main.rs` : serveur Axum qui embarque `dist/` avec `include_dir`, sert la variante compressée acceptée, gère les redirections des anciennes adresses (`/index.html` → `/`, en 308) et les en-têtes de sécurité.
- `deploy/` : exemples Caddy (`Caddyfile.*.example`), service systemd et pages 502/503 autonomes (`caddy-error-fallback/`) que Caddy sert quand le conteneur est arrêté.
- `dist/` : généré, ignoré par git.

## Développer

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements-build.txt
.venv/bin/python scripts/build_site.py
BIND_ADDR=127.0.0.1:8080 cargo run   # http://127.0.0.1:8080
```

Le contenu est embarqué à la compilation : après une modification dans `site/`, relancer `build_site.py` puis le serveur.

## Tests

```bash
cargo test   # routes, redirections, en-têtes, pages d'erreur, langues
```

## Déployer

```bash
python3 scripts/build_site.py   # dist/ n'est pas versionné : le générer avant l'image
docker compose up -d --build    # image distroless, conteneur en lecture seule, port 8080
```

En production, le build Python tourne dans un conteneur `python:3.13-slim` sur le LXC Docker du homelab, puis l'image est reconstruite ; Caddy gère le HTTPS. `MAINTENANCE_MODE=1` fait répondre les pages en 503 ; `/healthz` reste disponible.
