# Harmonisation des sites arthurp.fr — conception

## Intention

Arthur a huit sites sous `arthurp.fr`. Un visiteur qui passe de l'un à l'autre doit sentir qu'il est **chez la même
personne** : même style que le [portfolio](https://portfolio.arthurp.fr), et chaque site mène aux autres. Aujourd'hui
le hub, links et contact ont déjà le style du portfolio. regates et homelab ont une autre allure (en-tête différent,
thème sombre, pas de « feuilles »). clock et la page de connexion de gestion-sites-static ont leur propre univers.
Les liens entre sites sont très incomplets.

## Objectifs

1. **regates** et **homelab** sont refaits dans le style du portfolio (choix A d'Arthur) :
   - même barre du haut que le portfolio : logo « ARTHUR PUECHBERTY. » (bleu sur « PUECHBERTY. »), menu des sections
     en police mono majuscule, bouton bleu à droite ;
   - page faite de **feuilles** papier (`.sheet`) empilées sur le fond `--canvas`, avec en bas de chaque feuille la
     ligne `page-meta` (« RUBRIQUE / SOUS-TITRE … 02 — 08 ») et en haut de chaque section la marque « A/P — 0N » ;
   - **couverture** comme le portfolio : grand titre en Space Grotesk serré (« RÉGATES. », « MON HOMELAB. ») avec
     un mot en bleu, phrase en italique à empattements (« toutes mes courses depuis 2018 », « un serveur, fait
     maison »), étiquettes mono, photo ou schéma, pastille ronde jaune ;
   - les sections existantes deviennent des feuilles, avec les fonds de couleur du portfolio (menthe, brume, corail,
     jaune) répartis comme dans le portfolio ;
   - **thème clair seulement** : le thème sombre de regates et homelab est retiré.
2. **Pied de page commun « Mes sites »** sur les sept sites publics, juste avant le pied de page légal :
   hub (`arthurp.fr`), Portfolio, Régates, Homelab, Liens, Contact, Clock, dans cet ordre, chacun avec une ligne
   d'explication courte. Le site courant est marqué (« vous êtes ici ») et n'est pas un lien.
3. **Bouton « Tous mes sites »** dans la barre du haut de chaque site public : il descend vers le pied de page
   « Mes sites ». Sur le portfolio, il prend place à côté de « Exporter PDF ».
4. **Liens dans le contenu**, là où ils ont du sens :
   - portfolio, palmarès : « Voir l'historique des régates » mène à `regates.arthurp.fr`. Le lien FFVoile reste à côté ;
   - portfolio, « Mon homelab » (partie informatique) mène à `homelab.arthurp.fr` ;
   - hub : la section `#sites` ajoute les cartes Régates et Homelab, et la section `#homelab` mène à `homelab.arthurp.fr` ;
   - links : Régates (section voile, avant FFVoile) et Homelab (section projets) ;
   - regates : la partie profil mène au portfolio, au hub et au contact (déjà en partie fait) ;
   - homelab : la partie « Mes sites » de la page reste, et la liste vient du même ordre que le pied de page.
5. **clock** garde son fonctionnement d'outil plein écran et ses thèmes d'horloge. Dans son thème par défaut, la
   barre du haut prend le logo du portfolio. Le bloc « Mes sites » se trouve sous la surface de l'horloge, accessible
   en faisant défiler la page, et n'apparaît pas en mode plein écran.
6. **gestion-sites-static** (`sites.arthurp.fr`) est un outil d'administration privé. Sa page de connexion et son
   interface prennent le thème clair et la barre du portfolio, avec un lien « ← arthurp.fr ». Elles ne reçoivent pas
   le bloc « Mes sites » et ne sont pas listées dans le bloc (rien à y voir pour un visiteur).

## Non-objectifs

- Pas de changement du texte des sites, sauf les liens et les titres de couverture listés ci-dessus.
- Pas de nouvelle section ni de nouvelle fonction (regates garde ses données, homelab son état en direct).
- Pas de refonte du hub, de links ni de contact : ils gardent leur mise en page et reçoivent seulement le bloc
  « Mes sites », le bouton « Tous mes sites » et les liens du point 4.

## Anti-objectifs (échec même si « ça marche »)

- Un site qui dépend d'un autre pour s'afficher (feuille de style ou police chargée depuis un autre domaine).
- Casser l'export PDF du portfolio : le bloc « Mes sites » et le bouton n'y apparaissent pas.
- Casser regates (collecte, carte, graphique, tableau filtrable) ou homelab (état en direct, rafraîchissement).
- Une IP, un port ou une version qui apparaît sur un site ou dans un dépôt public.
- Une liste « Mes sites » différente d'un site à l'autre.

## Contraintes

- Approche 1 : **chaque dépôt garde sa copie** du style et du bloc « Mes sites ». La référence est le portfolio
  (`site/site.css`, `site/index.html`). Chaque dépôt a un **test** qui vérifie que la page d'accueil contient les sept
  URL du bloc, dans l'ordre :
  - Rust (`cargo test`) pour regates, homelab, gestion-sites-static ;
  - Python, dans le script de construction, pour hub, portfolio, links, contact et clock.
- Polices : Space Grotesk, DM Sans, DM Mono, embarquées dans chaque site. Couleurs : celles du portfolio
  (`--canvas #e5e5e1`, papier, encre `#1e252b`, bleu `#2447d8`, corail `#f28f70`, menthe, brume, jaune).
- Politique de sécurité (CSP) inchangée : tout reste servi par le site lui-même.
- Déploiement comme aujourd'hui :
  - images construites sur le PC, puis `docker save | docker load` dans le LXC docker ;
  - les sites statiques régénèrent `dist/` avant la construction ;
  - push GitHub de chaque dépôt.
- Accessibilité au moins égale à l'existant : contrastes du portfolio, menu au clavier, `aria-current="page"` sur le
  site courant du bloc.

## Approches envisagées

| | Approche | Verdict |
|---|---|---|
| **1** | Copie du style dans chaque dépôt, référence = portfolio, test de la liste des sites dans chaque dépôt | **Retenue** : chaque site reste autonome, comme hub/links/contact aujourd'hui |
| 2 | Dépôt « charte » commun branché dans chaque projet | Écartée : deux chaînes de construction différentes (Python et Rust), trop de complexité |
| 3 | Feuille de style servie par `arthurp.fr` et chargée par tous | Écartée : un site tombe en panne → les autres perdent leur style, CSP à assouplir |

## Ce qui reste au choix du développeur

- Le découpage exact des sections de regates et homelab en feuilles et le choix des fonds de couleur, dans l'esprit
  du portfolio.
- Le texte court de chaque site dans le bloc « Mes sites » (une ligne, sans jargon).
- La façon d'intégrer le bloc dans clock sans gêner le plein écran.
- La mise en page sur téléphone, qui suit celle du portfolio.

## Choix faits par Claude (à vérifier par Arthur)

- sites.arthurp.fr n'est pas dans le bloc « Mes sites » (outil privé) et ne reçoit pas le bloc.
- Le thème sombre disparaît aussi de gestion-sites-static, pour rester cohérent.
- L'ordre du bloc : hub, Portfolio, Régates, Homelab, Liens, Contact, Clock.
- Le lien FFVoile reste à côté du nouveau lien vers regates.
