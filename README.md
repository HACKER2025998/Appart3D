# Appart3D

Appart3D est une vitrine web responsive pour une entreprise qui met des appartements et des villas en location. Le projet commence par une expérience frontend utilisable : découverte des logements, recherche visuelle, favoris, aperçu de visite 3D, connexion de démonstration et aperçu du panneau d’administration.

## État du projet

Cette première version est une maquette frontend. Les logements, les disponibilités, les prix, les avis et les indicateurs d’administration viennent de données locales de démonstration. Aucun compte n’est créé, aucun paiement n’est traité et aucune réservation n’est enregistrée. Le bouton de visite ouvre un aperçu immersif illustratif, pas encore un vrai modèle 3D navigable. L’assistant en bas à droite est une entrée visuelle sans intelligence conversationnelle.

L’anglais est la langue par défaut. Le sélecteur montre également le français, l’éwé et le kabiyè comme première base de traduction. Les textes kabiyè et éwé sont une maquette à faire relire par des locuteurs avant publication. Les autres langues pourront être ajoutées sans modifier les écrans : les libellés sont regroupés dans `src/App.vue`.

## Démarrer avec Docker

Prérequis : Docker Engine et le plugin Docker Compose.

```bash
cd ~/repogit/Appart3D
docker compose up --build
```

Ouvrir ensuite [http://localhost:5173](http://localhost:5173). Le montage du dossier source permet à Vite de recharger la page lors des changements de fichiers. Pour arrêter le service, utiliser `Ctrl+C`, puis `docker compose down`.

## Démarrer sans Docker

Prérequis : Node.js 22 ou une version compatible avec Vite.

```bash
cd ~/repogit/Appart3D
npm install
npm run dev
```

Vite affiche l’adresse locale à ouvrir. `npm run build` produit les fichiers statiques de production dans `dist/`.

## Arborescence expliquée

```text
Appart3D/
├── .dockerignore          Fichiers exclus de l’image Docker
├── .gitignore             Dépendances, build et secrets locaux exclus de Git
├── Dockerfile             Image de développement Node/Vite
├── compose.yaml           Service web, port local et rechargement à chaud
├── index.html             Document HTML, métadonnées, polices et point de montage Vue
├── package.json           Dépendances et commandes npm
├── vite.config.js         Branchement du plugin Vue dans Vite
└── src/
    ├── App.vue             Écran principal, état local et interactions de la maquette
    ├── main.js             Création de l’application Vue et chargement du style global
    ├── data/
    │   └── properties.js   Jeu de logements de démonstration
    └── styles/
        └── main.css        Palette, mise en page, composants et adaptations responsive
```

## Comment les fichiers se parlent

1. Le navigateur ouvre `index.html`. La balise `#app` reçoit l’interface.
2. `src/main.js` crée l’application Vue avec `App.vue` et charge `src/styles/main.css`.
3. `App.vue` importe `properties` depuis `src/data/properties.js`. Ces données alimentent les cartes, les filtres et la fenêtre de visite.
4. Les interactions de démonstration restent dans l’état Vue local : `selectedType` filtre la collection, `saved` garde les favoris pendant la session, `locale` change les libellés et les booléens ouvrent ou ferment les fenêtres.
5. `main.css` porte les styles partagés et les règles responsive. Les points de rupture réorganisent navigation, recherche, cartes et fenêtres pour tablette et mobile.
6. Docker lance le serveur Vite dans le conteneur et publie son port `5173` sur le même port de la machine.

## Écrans et composants de la maquette

- L’en-tête donne accès aux séjours, à la visite 3D, au changement de langue, à la connexion et à l’inscription.
- Le grand visuel d’accueil présente la marque et dirige vers la collection.
- La recherche expose destination, dates et voyageurs. Ces champs sont visuels pour le moment.
- La collection présente les logements, leurs caractéristiques, prix par nuit, note, favoris et catégorie.
- « Explore in 3D » ouvre une scène de visite illustrative avec nom, emplacement et pièces annoncées. Un futur viewer pourra remplacer cette scène.
- La fenêtre de compte propose une adresse e-mail et des boutons Google/Facebook de démonstration. Les fournisseurs ne sont pas connectés.
- Le panneau « Admin preview » montre des indicateurs et des raccourcis visuels. Les données ne sont pas celles d’une entreprise réelle.
- Le bouton assistant ouvre actuellement la fenêtre de compte. Il sera remplacé plus tard par l’assistant texte puis vocal.

## Choix techniques

Vue 3 et Vite donnent une base frontend légère et rapide à modifier. Docker fournit un environnement de travail reproductible. Les photos de la maquette sont chargées depuis Unsplash ; une connexion Internet est donc nécessaire pour les afficher. Pour la mise en production, il faudra héberger des images autorisées dans le projet ou dans un stockage média dédié.

Le besoin cite Django et FastAPI. Ils ne sont pas ajoutés dans cette première tranche, car aucun backend n’est demandé à ce stade. Avant de créer les deux services, il faudra définir leur responsabilité : par exemple Django pour les comptes, l’administration et le cœur métier, FastAPI pour un service spécialisé (recherche, disponibilité ou assistant). Éviter de dupliquer la même logique métier dans les deux applications. La base de données, le fournisseur de paiement, l’OTP e-mail, les cartes, le stockage des modèles 3D et la sécurité seront décidés dans les branches backend dédiées.

## Git et branches

Le dépôt distant configuré est `https://github.com/HACKER2025998/Appart3D.git`. `main` représente la version livrable. `develop` rassemble le développement courant. Les branches de fonctionnalité partent de `develop`, puis sont fusionnées vers `develop` après revue. Une version validée de `develop` pourra ensuite être fusionnée dans `main`.

Branches prévues :

| Branche | Sujet |
| --- | --- |
| `develop` | Intégration des fonctionnalités en cours |
| `feature/frontend-marketplace` | Accueil, recherche et catalogue responsive |
| `feature/immersive-3d-preview` | Viewer 3D interactif et médias de visite |
| `feature/admin-console` | Gestion des biens, clients, réservations et disponibilités |
| `feature/i18n-foundation` | Traductions maintenables, dont éwé et kabiyè relus |
| `feature/auth-otp` | Comptes, connexion et validation e-mail OTP |
| `feature/booking-payments` | Réservation, calendrier et paiement |

Créer une branche de travail depuis `develop` avec :

```bash
git switch develop
git pull
git switch -c feature/nom-du-sujet
```

Après une fonctionnalité, publier sa branche et ouvrir une pull request vers `develop` :

```bash
git push -u origin feature/nom-du-sujet
```

## Suite du développement

1. Faire valider la direction visuelle et compléter les traductions par des locuteurs.
2. Définir les entités métier : logement, pièce, média, disponibilité, tarif, utilisateur, réservation et paiement.
3. Choisir une source de vérité pour les disponibilités et un prestataire de paiement adapté aux pays servis.
4. Ajouter les services backend, migrations, OTP, rôles client/administrateur et configuration par variables d’environnement.
5. Remplacer les données locales par des appels API et brancher le viewer sur des modèles/photos 360° autorisés.
6. Connecter cartes et localisation après choix du fournisseur et des règles de confidentialité.

Ne jamais ajouter de clé SMTP, Firebase, paiement ou autre secret au dépôt. Les secrets locaux iront dans un fichier `.env` ignoré par Git ; un fichier `.env.example` documentera uniquement les noms attendus.
