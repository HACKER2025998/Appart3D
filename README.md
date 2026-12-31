# Appart 3D

Site de location d'appartements, lofts et villas que l'on **visite en 3D avant de réserver**, comme dans un jeu vidéo : on marche dans le séjour, la cuisine, les chambres et la salle de bain, de jour ou en soirée. Location à la nuit ou au mois.

![Accueil](docs/accueil.webp)

| Visite 3D | Recherche et carte |
|---|---|
| ![Visite 3D](docs/visite.webp) | ![Recherche](docs/recherche.webp) |

## Lancer le projet

Il faut seulement [Docker](https://docs.docker.com/get-docker/) (Docker Desktop sous Windows et macOS) et Git.

```bash
git clone https://github.com/HACKER2025998/Appart3D.git
cd Appart3D
./start.sh
```

Sous Windows, double-cliquez sur `start.bat`, ou lancez `powershell -ExecutionPolicy Bypass -File start.ps1`.

Le script vérifie Docker, crée le fichier `.env`, construit et démarre tout, attend que chaque service réponde, puis ouvre le site.

| Adresse | Contenu |
|---|---|
| http://localhost:5173 | Le site (aussi depuis un téléphone sur le même Wi-Fi : `http://IP-du-PC:5173`) |
| http://localhost:8000/docs | Documentation interactive de l'API |
| http://localhost:8001 | Back-office Django, ouvert depuis le bouton en bas du menu Administration |

Autres commandes : `./start.sh stop` (arrêter, sans perdre les données), `./start.sh logs` (journaux), `./start.sh test` (tests de l'API). Sous Windows : `start.bat stop`, etc.

### Premier test, en deux minutes

1. Cliquez sur **Register** et créez un compte.
2. Sans SMTP configuré, le code à 6 chiffres **s'affiche à l'écran** : cliquez dessus. Avec SMTP, il arrive par e-mail.
3. Sur un poste neuf, **le premier compte créé est administrateur** : le menu **Admin** apparaît.
4. Ouvrez un logement, lancez la visite 3D, choisissez des dates, payez (paiement simulé), puis regardez **My stays**.

### Réglages (`.env`)

Le fichier est créé au premier lancement et n'est jamais envoyé sur GitHub. Après une modification, relancez `./start.sh`.

| Variable | Rôle |
|---|---|
| `ADMIN_EMAILS` | Adresses administratrices, séparées par des virgules. Si elle est remplie, la règle du « premier compte » ne s'applique plus. |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM`, `SMTP_USE_SSL` | Envoi des codes. Avec Gmail, utilisez un « mot de passe d'application ». `SMTP_HOST` vide : mode test. |
| `OTP_HASH_SECRET` | Clé qui protège les codes en base. Générée par le script. |

## Ce que fait le site

- **Comptes** : inscription, puis à **chaque** connexion mot de passe **et** code reçu par e-mail. Mot de passe oublié, appareils connectés, suppression du compte.
- **Recherche** : ville, type, dates, prix, chambres, salles de bain, voyageurs. Grille et carte liées, tri par distance.
- **Localisation** : la ville est estimée d'après le fuseau horaire ; la position exacte n'est lue que si l'on touche le bouton « Autour de moi », et elle reste dans le navigateur.
- **Visite 3D** : marche au clavier, à la souris, au doigt ou au joystick, plan, vue maquette, passage jour/soir.
- **Réservation** : calendrier, tarif mensuel dès 28 nuits, dates gardées 30 minutes, annulation, avis après le séjour, notifications.
- **Administration** : revenus, logements (fiche, photos, visibilité, jours bloqués), réservations, clients et droits, messages.
- **Assistant** : répond par écrit ou à la voix. Il tourne dans le navigateur, sans IA ni serveur, pour l'instant.
- **Langues** : anglais (par défaut), français, espagnol, portugais, allemand, arabe (de droite à gauche), chinois. Ewe et kabiyè sont **partiels**, voir [Limites](#limites-connues).

## Comment les morceaux se parlent

```
Navigateur ── http://localhost:5173 ──► web (nginx)
   │                                     ├─ fichiers du site (Vue compilé), modèles 3D, images
   │                                     └─ /api et /media ──► api (FastAPI, port 8000) ──► SMTP
   │                                                              │
   │                                                     volume Docker « appart3d_data »
   │                                                      appart3d_v2.sqlite3 + photos
   │                                                              │
   └── http://localhost:8001 ──► backoffice (Django) ─────────────┘

studio/ (Blender) ──► public/homes/  : produit une fois, livré avec le dépôt
```

1. Le navigateur charge le site depuis **nginx**, qui relaie `/api` vers FastAPI : une seule adresse, donc pas de réglage CORS.
2. **FastAPI** possède la base et toutes les règles : prix, disponibilité, droits. Le navigateur n'envoie jamais de prix.
3. **Django** lit la même base pour la consultation avancée. Son schéma reste géré par FastAPI ; Django garde ses propres sessions dans un autre fichier.
4. La **visite 3D** ne passe pas par l'API : le navigateur lit directement `public/homes/<logement>/`.

### Une connexion, pas à pas

1. `POST /api/auth/login` vérifie le mot de passe (scrypt) et bloque après 8 échecs en 15 minutes. La réponse contient un *défi*, jamais une session.
2. Un code est envoyé. La base n'en garde qu'une empreinte ; il expire après 10 minutes ou 5 erreurs.
3. `POST /api/auth/verify` échange le défi et le code contre un jeton de 14 jours, lui aussi stocké sous forme d'empreinte.
4. Le navigateur joint ce jeton à chaque appel (`src/lib/api.js`).

### Une réservation, pas à pas

1. `GET /api/homes/{logement}/quote` calcule le prix.
2. `POST /api/bookings` ouvre une transaction exclusive, revérifie les dates, puis les garde 30 minutes. Deux clients simultanés ne peuvent donc pas obtenir la même nuit.
3. `POST /api/bookings/{id}/pay` confirme, enregistre un paiement **simulé** et prévient le client.

### Le passage vers Django

Le bouton du menu Administration demande un ticket à FastAPI (`POST /api/admin/ticket`). Django le consomme une seule fois et ouvre une session d'une heure. Il n'y a donc pas de second mot de passe.

## Les fichiers, dans l'ordre de création

Le projet a démarré par une première maquette, encore visible dans l'historique Git. La version 2 a été réécrite dans cet ordre, qui est aussi le meilleur ordre de lecture.

### 1. `studio/` : fabriquer les logements

Des scripts Python exécutés par Blender. **Inutile pour lancer le site** : les résultats sont dans `public/`.

| Fichier | Contenu |
|---|---|
| `fetch_assets.py` | Télécharge meubles, matières et ciels libres (Poly Haven, CC0). |
| `kit.py` | Boîte à outils : murs, portes, vitrages, cuisine, sanitaires, rideaux, lampes, matières. |
| `plans.py` | Trois plans (loft, résidence, villa), quatre styles, et `HOMES`, la liste des huit logements. |
| `build.py` | Pour un logement : photos, lumière précalculée jour/soir, modèle `home.glb`, `tour.json`. |
| `scenes.py` | Les images de l'accueil et de la page de connexion. |
| `skies.sh` | Convertit les ciels pour le navigateur. |

### 2. `backend/` : l'API

| Fichier | Contenu |
|---|---|
| `app/config.py` | Réglages lus dans l'environnement et constantes (durées, frais, seuil mensuel). |
| `app/db.py` | Tables SQLite, connexion, transactions, chargement initial. |
| `app/seed.json` | Les huit logements de départ. |
| `app/security.py` | Mots de passe, empreintes, sessions, droits. |
| `app/mailer.py` | Envoi des e-mails, ou affichage du code en mode test. |
| `app/auth.py` | Inscription, connexion, code, mot de passe, profil, appareils. |
| `app/catalog.py` | Logements, disponibilité, prix, favoris, messages. |
| `app/bookings.py` | Réservation, paiement simulé, annulation, avis, notifications. |
| `app/admin.py` | Tout ce que fait l'administration. |
| `app/main.py` | Assemble les routes. |
| `tests/test_api.py` | Parcours complets : connexion, dates concurrentes, droits. |

### 3. `backoffice/` : Django

`office/settings.py` (deux bases), `models.py` (tables de l'API, sans migration), `admin.py` (écrans), `urls.py` (entrée par ticket).

### 4. `src/` : le site

| Fichier | Contenu |
|---|---|
| `main.js`, `router.js`, `App.vue` | Démarrage, adresses des pages et accès, cadre commun. |
| `lib/api.js` | Appels à l'API et jeton. |
| `lib/store.js` | État partagé : compte, favoris, devise, position, messages. |
| `lib/i18n.js`, `locales/*.json` | Traductions. |
| `lib/format.js`, `lib/reveal.js` | Prix et dates ; apparition au défilement. |
| `styles/base.css` | Couleurs, boutons, champs. |
| `components/` | Éléments réutilisés : logo, calendrier, carte géographique, assistant, en-tête... |
| `tour/grid.js` | Où l'on peut marcher : obstacles et recherche de chemin. |
| `tour/engine.js` | Moteur de visite : lumière, reflets, miroirs, déplacements. |
| `views/` | Une page par fichier : `Landing`, `Auth`, `Search`, `HomePage`, `Tour`, `Checkout`, `Trips`, `Saved`, `Settings`, `Admin`. |

### 5. À la racine

`Dockerfile` et `nginx.conf` (site), `compose.yaml` (les trois services), `compose.dev.yaml` (rechargement à chaud), `start.sh`, `start.ps1`, `start.bat`, `.env.example`.

## Pourquoi la 3D paraît réelle

Calculer une vraie lumière en direct est trop lourd pour un téléphone. Blender la calcule donc **à l'avance**, avec les rebonds sur les murs, et l'enregistre dans des images appelées *lightmaps* : une pour le jour, une pour le soir. Le navigateur les applique, fait le fondu entre les deux, et n'ajoute que ce qui dépend du point de vue : reflets, vitres, miroirs, eau.

Les photos des fiches viennent du même modèle. La résolution baisse d'elle-même si l'appareil ralentit.

Pour refaire un logement (Blender 4.5, ImageMagick 7, plusieurs Go d'espace, environ 10 minutes par logement) :

```bash
python3 studio/fetch_assets.py
blender -b -P studio/build.py -- sika-loft all     # ou : test (brouillon), photos, bake
```

## Travailler sur le code

```bash
docker compose -f compose.yaml -f compose.dev.yaml up --build    # rechargement à chaud
```

- **Ajouter un logement** : menu Admin, « Add a home ». Il peut reprendre une visite 3D existante ou n'avoir que des photos.
- **Ajouter une langue** : copiez `src/locales/en.json`, traduisez, ajoutez le code dans `LANGS` (`src/lib/i18n.js`). Une clé manquante s'affiche en anglais.
- **Repartir de zéro** : `docker compose down -v` efface **tous** les comptes et réservations.

Branches : `main` (version testée), `develop` (intégration), `feature/...` (une par sujet, fusionnée dans `develop`).

## En cas de problème

| Symptôme | Solution |
|---|---|
| « Docker ne répond pas » | Ouvrez Docker Desktop. Sous Linux : `sudo systemctl start docker`. |
| Port déjà pris | Arrêtez l'autre programme, ou changez le premier nombre du port dans `compose.yaml`. |
| Le code n'arrive pas | Regardez les indésirables, puis `./start.sh logs`. Vérifiez `SMTP_*`. |
| Le menu Admin n'apparaît pas | Ajoutez votre adresse à `ADMIN_EMAILS`, relancez, reconnectez-vous. |
| La 3D ne s'affiche pas | Activez l'accélération matérielle du navigateur. |
| Micro ou position refusés sur téléphone | Les navigateurs les réservent à HTTPS et à `localhost`. |

## Limites connues

- **Aucun vrai paiement** : la page est une simulation, les champs de carte ne sont ni modifiables ni envoyés.
- Les logements sont **fictifs**. Les taux de change sont indicatifs ; les prix sont fixés en dollars.
- **Ewe et kabiyè** : quelques textes seulement, à faire relire par des locuteurs. Le reste s'affiche en français.
- L'assistant reconnaît des mots-clés. La dictée dépend du navigateur (Chrome, Edge, Safari).
- La configuration vise un usage **local**. Avant une mise en ligne : HTTPS, `APP_ENV=production`, SMTP réel, sauvegardes de la base.

## Crédits

Meubles, matières et ciels : [Poly Haven](https://polyhaven.com) (CC0). Cartes : © contributeurs [OpenStreetMap](https://www.openstreetmap.org/copyright) ; satellite : Esri. Police : Figtree (OFL).
