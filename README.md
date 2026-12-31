# Appart3D

Application de location d’appartements et de villas avec catalogue public, carte interactive, visite 3D, comptes protégés par code e-mail, réservation, paiement simulé et espace d’administration.

## Démarrage rapide

Docker Desktop (Windows) ou Docker Engine avec Compose v2 (Linux/macOS) doit être installé et démarré. Clone le dépôt, puis lance le script correspondant au système.

### Linux / macOS

```bash
git clone https://github.com/HACKER2025998/Appart3D.git
cd Appart3D
chmod +x start.sh
./start.sh
```

### Windows PowerShell

```powershell
git clone https://github.com/HACKER2025998/Appart3D.git
cd Appart3D
powershell -ExecutionPolicy Bypass -File .\start.ps1
```

Au premier lancement, le script crée `.env`, construit les deux images et démarre l’API puis le frontend. Il attend leurs réponses et ouvre l’application dans le navigateur.

- Application : [http://localhost:5173](http://localhost:5173)
- Documentation interactive de l’API : [http://localhost:8000/docs](http://localhost:8000/docs)
- État de l’API : [http://localhost:8000/api/health](http://localhost:8000/api/health)

Les données SQLite sont gardées dans un volume Docker nommé `appart3d_data`, y compris après redémarrage des conteneurs. Pour arrêter l’application :

```bash
docker compose down
```

Pour supprimer aussi la base locale :

```bash
docker compose down --volumes
```

## OTP e-mail

L’OTP est réellement généré, stocké sous forme de hash, limité dans le temps et vérifié par l’API. Les codes expirent après 10 minutes et cinq erreurs bloquent le code. Les demandes sont espacées d’au moins 30 secondes.

Le dépôt ne peut pas envoyer de mail sans identifiants SMTP. Pour travailler immédiatement, le profil Docker local affiche le code de développement dans la fenêtre de connexion et dans les journaux de l’API. Pour recevoir le code par e-mail, complète le fichier `.env` créé par le script :

```dotenv
SMTP_HOST=smtp.example.com
SMTP_PORT=587
SMTP_USER=ton-compte-smtp
SMTP_PASSWORD=ton-mot-de-passe-smtp
SMTP_FROM=adresse-expediteur-verifiee@example.com
SMTP_USE_SSL=false
ADMIN_EMAILS=assihjoana@gmail.com
OTP_HASH_SECRET=une-longue-valeur-secrete-aleatoire
```

Redémarre ensuite les services avec `docker compose up -d --build`. Pour un fournisseur SMTP qui impose SSL direct, utilise son port SSL et `SMTP_USE_SSL=true`. L’adresse `assihjoana@gmail.com` est autorisée à ouvrir l’administration, mais ce n’est pas un identifiant SMTP. Les identifiants ne doivent jamais être ajoutés à Git. En production, désactive le mode local, protège les secrets et configure HTTPS.

## Fonctionnalités livrées

- **Accueil et catalogue** : design responsive anglais par défaut, fiches, filtre de type, prix, avis, favoris conservés dans le navigateur et détails d’un logement.
- **Langues** : anglais, français, éwé et kabiyè dans le sélecteur. Les libellés éwé/kabiyè sont une première base et doivent être relus par des locuteurs avant diffusion.
- **Carte connectée** : tuiles OpenStreetMap, marqueurs de prix liés aux annonces, zoom et bouton de géolocalisation avec demande de permission du navigateur. Les coordonnées des logements de démonstration sont autour de Bali. Un service de géocodage/adresses et une politique de localisation restent à choisir.
- **Visite 3D** : scène interactive Three.js générée dans le navigateur, avec plan en coupe, salon, chambre, cuisine et salle de bain. Glisser pour tourner, molette/pincement pour zoomer et boutons pour aller dans une pièce. Ce modèle démontre l’expérience et ne représente pas le plan mesuré d’un logement réel. Il peut être remplacé par des scans ou modèles 3D validés.
- **Comptes** : inscription et connexion par OTP e-mail, session locale conservée dans le navigateur et déconnexion.
- **Réservations** : choix des dates et voyageurs, contrôle de chevauchement des séjours confirmés, calcul du total et conservation en base SQLite. Une réservation en attente de paiement libère son créneau après 30 minutes.
- **Paiement** : parcours de checkout avec choix de méthode de démonstration, puis réservation confirmée et référence fictive. Aucun numéro de carte n’est collecté, aucun prestataire n’est appelé et aucun argent n’est débité.
- **Administration** : accès pour les adresses `ADMIN_EMAILS`, création d’annonces, changement de prix et publication/masquage. Les réservations du compte s’affichent depuis la fenêtre « My bookings ».
- **Assistant** : fenêtre frontend de démonstration seulement. Les réponses automatiques et la voix ne sont pas branchées.

## Structure du dépôt

```text
Appart3D/
├── .env.example              Noms des réglages locaux SMTP, OTP et administrateur
├── compose.yaml              Services API, frontend, ports et volume SQLite
├── Dockerfile                Image de développement Vue/Vite
├── start.sh                  Initialisation et démarrage Linux/macOS
├── start.ps1                 Initialisation et démarrage Windows PowerShell
├── index.html                Entrée HTML, méta-données et polices
├── package.json              Dépendances Vue, Vite, Leaflet et Three.js
├── vite.config.js            Plugin Vue et proxy /api vers FastAPI
├── backend/
│   ├── Dockerfile             Image Python de l’API
│   ├── requirements.txt       FastAPI et Uvicorn
│   └── app/main.py            OTP, sessions, annonces, réservations et paiements fictifs
└── src/
    ├── App.vue                Écran public et parcours d’authentification/réservation
    ├── main.js                Montage de Vue et chargement des styles
    ├── components/
    │   ├── ApartmentViewer.vue Scène 3D Three.js et navigation des pièces
    │   └── MapExperience.vue   Carte Leaflet, OpenStreetMap et géolocalisation
    ├── data/properties.js     Annonces de secours affichées si l’API est indisponible
    ├── services/api.js        Appels HTTP, session et fonctions frontend de l’API
    └── styles/main.css        Palette, composants, modales et adaptation responsive
```

## Comment l’application fonctionne

1. `start.sh` ou `start.ps1` vérifie Docker et Compose, crée `.env` depuis `.env.example` si besoin, exécute `docker compose up --build -d`, attend que l’API et le frontend répondent, puis ouvre `http://localhost:5173`.
2. Compose démarre `api` et `web`. `web` publie Vite sur le port `5173`. Vite transmet les requêtes `/api` à `api:8000` dans le réseau Docker.
3. FastAPI crée les tables SQLite au démarrage. Le catalogue initial est inséré une fois. Les comptes, OTP, sessions, annonces, réservations et reçus de paiement simulés sont gardés dans le volume `appart3d_data`.
4. `src/main.js` monte `App.vue`. L’écran charge les annonces depuis `GET /api/properties`, avec `src/data/properties.js` en secours.
5. `src/services/api.js` centralise les requêtes et ajoute le jeton de session aux appels privés. Le jeton brut reste dans `localStorage`; la base ne garde que son hash.
6. `App.vue` orchestre catalogue, langue, fenêtres, OTP, détails, réservation, paiement simulé et opérations admin.
7. `MapExperience.vue` dessine les annonces avec Leaflet. `ApartmentViewer.vue` construit le mobilier et les murs en primitives Three.js, sans modèle distant obligatoire.

## API locale

| Méthode | Route | Accès | Rôle |
| --- | --- | --- | --- |
| `GET` | `/api/health` | Public | Vérifie que l’API répond |
| `GET` | `/api/properties` | Public | Liste les annonces publiées, avec filtre optionnel disponibilité/dates/voyageurs |
| `POST` | `/api/auth/request-otp` | Public | Génère puis envoie ou affiche un code local |
| `POST` | `/api/auth/verify-otp` | Public | Vérifie un code et ouvre une session |
| `GET` | `/api/auth/me` | Session | Retourne l’utilisateur |
| `POST` | `/api/bookings` | Session | Vérifie les dates et crée une réservation en attente |
| `GET` | `/api/bookings/me` | Session | Liste les réservations du compte |
| `POST` | `/api/payments/mock` | Session | Simule le paiement et confirme la réservation |
| `GET` | `/api/admin/properties` | Admin | Liste toutes les annonces |
| `POST` | `/api/admin/properties` | Admin | Ajoute une annonce |
| `PATCH` | `/api/admin/properties/{id}` | Admin | Change le prix ou la visibilité |
| `GET` | `/api/admin/users` | Admin | Liste les comptes et leur nombre de réservations |
| `PATCH` | `/api/admin/users/{id}` | Admin | Active ou désactive un compte client |
| `GET` | `/api/admin/bookings` | Admin | Liste toutes les réservations et clients |
| `PATCH` | `/api/admin/bookings/{id}` | Admin | Annule une réservation |

## Développement sans conteneurs

Le mode conseillé reste Docker pour obtenir le proxy API correctement configuré. Pour le frontend seul, utiliser Node compatible avec Vite, puis `npm install` et `npm run dev`. Pour lancer l’API directement, créer un environnement Python dans `backend`, installer `requirements.txt`, puis exécuter `uvicorn app.main:app --reload --port 8000` depuis le dossier `backend`.

## Décisions et étapes suivantes

- Vue 3/Vite porte l’interface. FastAPI porte les premières routes afin de garder le frontend accessible et d’avoir un service API simple à lancer.
- SQLite permet une installation locale sans service de base externe. Si l’application est publiée ou utilisée simultanément par beaucoup de clients, migrer vers PostgreSQL et exécuter des migrations versionnées.
- Django n’est pas ajouté en parallèle à FastAPI : les deux frameworks ne doivent pas posséder la même logique. On pourra décider plus tard si Django remplace certaines responsabilités ou si FastAPI reste le backend unique.
- Brancher un fournisseur de paiement seulement après choix du prestataire et du pays d’exploitation. Le checkout actuel n’est jamais une transaction réelle.
- Ajouter de vrais plans/scans 3D par logement, photos autorisées, calendriers de maintenance, remboursements, reçus, rôles admin détaillés, journal d’audit, gestion des clients et traductions relues.
- Héberger les images plutôt que dépendre d’Unsplash à l’exécution. Les photos visibles sont des images distantes de démonstration.
- La carte transmet une demande de localisation au navigateur uniquement après clic. OpenStreetMap sert les tuiles ; le geocoding et les adresses exactes ne sont pas stockés.

## Branches Git

`main` porte les versions livrables, `develop` intègre les travaux, et les branches de fonctionnalité partent de `develop`. Les branches préparées localement sont listées ici :

- `feature/frontend-marketplace` : accueil et catalogue responsive.
- `feature/immersive-3d-preview` : visite 3D.
- `feature/admin-console` : catalogue et gestion admin.
- `feature/i18n-foundation` : langues.
- `feature/auth-otp` : OTP et comptes.
- `feature/booking-payments` : réservations et checkout simulé.
- `feature/map-and-assistant-preview` : carte et fenêtre assistant.

Créer puis publier une nouvelle branche de travail avec `git switch develop`, `git pull`, `git switch -c feature/nom-du-sujet` puis `git push -u origin feature/nom-du-sujet`. Fusionner les fonctionnalités vers `develop`, puis promouvoir une version validée vers `main`.
