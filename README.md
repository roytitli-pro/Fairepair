# Fair'repair 🚲

> **Plateforme de réservation de réparation de vélos** — Projet de synthèse **BTS SIO SLAM**
> (Services Informatiques pour l'Organisation, option SLAM — 2ᵉ année)

Fair'repair met en relation des **clients** qui veulent faire réparer leur vélo et des
**réparateurs** de proximité qui proposent leurs services. Un **modérateur** veille à la
qualité (comptes, services, avis, signalements). L'application est développée en
**Python 3 + Flask**, selon une architecture **MVC** sur la base **MySQL** d'origine,
en conservant les URLs `index.php?route=…`, le CSS et les assets du projet initial.

| Python | Base de données | Front | Cartographie | Paiement |
|---|---|---|---|---|
| 3.12 + Flask 3 (MVC, sans ORM) | MySQL / MariaDB (PyMySQL, requêtes paramétrées) | Jinja2 + HTML5 & CSS3 (thème vert écolo, 691 lignes) | Leaflet + OpenStreetMap | Stripe Checkout *(mode test)* ou simulation |

**Volumétrie :** 29 fichiers Python · 2 851 lignes de Python · 32 gabarits Jinja2 · 691 lignes de CSS · 11 tables · 37 routes · 12 mesures de sécurité

> L'ancienne version PHP est conservée comme copie de sécurité dans `Fair'repair-rendu\code`
> (hors du dépôt Git actif). Ce dépôt contient **uniquement** la version Python/Flask dans `code/`.

---

## 📑 Sommaire

1. [Fonctionnalités](#-fonctionnalités)
2. [Captures d'écran](#-captures-décran)
3. [Architecture](#-architecture)
4. [Base de données](#-base-de-données)
5. [Installation](#-installation)
6. [Comptes de démonstration](#-comptes-de-démonstration)
7. [Sécurité](#-sécurité)
8. [Structure du projet](#-structure-du-projet)
9. [Vérification](#-vérification)
10. [Versionnement (Git)](#-versionnement-git)
11. [Pistes d'évolution](#-pistes-dévolution)
12. [Crédits](#-crédits)

---

## ✨ Fonctionnalités

### Visiteur (sans compte)
- Page d'accueil présentant les services, avec une identité visuelle « éco-responsable ».
- **Carte des réparateurs** (Leaflet / OpenStreetMap) : un marqueur par atelier géolocalisé et
  **un cercle par service** représentant son rayon d'action.
- **Fiche publique d'un service** : description, tarif, rayon, note moyenne et **avis validés**.
- **Profil public d'un réparateur** : entreprise, description, position, services et avis.
- **CGU / RGPD** consultables librement.

### Client
- Inscription avec **acceptation des CGU tracée en base** (date + version).
- **Mot secret obligatoire** dès l'inscription, utilisé pour récupérer son mot de passe.
- Réservation d'un service (adresse + date), **modification ou annulation d'une demande en cours**
  (`en_attente` uniquement, et uniquement par son auteur).
- **Devis** envoyé par le réparateur : consultation, **acceptation ou refus**.
- **Paiement** : Stripe Checkout (mode test) si une clé API est fournie, sinon **simulation**
  (carte / espèces / virement). **Aucune donnée bancaire n'est stockée.**
- **Avis** (note 1–5 + commentaire) sur une réservation terminée — soumis à modération.
- **Signalement** d'un problème sur une intervention (visible par son auteur et la modération).
- Tableau de bord personnel (menu latéral, thème bleu).

### Réparateur
- **Devenir réparateur** depuis le profil (entreprise, SIRET, latitude/longitude).
- Publication / modification / suppression de services, avec **upload de photo sécurisé**.
- Tableau de bord : demandes en attente, rendez-vous à venir, historique ; **devis obligatoire**
  avant confirmation d'une demande.
- Changement du statut d'une réservation : **confirmer / annuler / terminer**.
- **Gains** : chiffre d'affaires, encaissé, nombre d'interventions, détail.
- **Mes avis** : avis reçus avec leur statut de modération (en attente / publié / masqué).
- Tableau de bord dédié (menu latéral, thème vert) — un compte peut être **client + réparateur**.

### Modérateur
- Tableau de bord : compteurs (utilisateurs, suspendus, services, réservations, signalements, avis).
- **Gestion des comptes** : consultation, recherche, filtre par rôle, **suspension, réactivation,
  suppression** d'un compte client ou réparateur. Un compte suspendu est immédiatement déconnecté
  et ne peut plus se connecter, réinitialiser son mot de passe ni utiliser son cookie mémorisé.
- **Supervision des services** : liste de tous les services publiés et retrait d'un service abusif.
- **Signalements** : consultation détaillée, suivi du statut
  (`ouvert` → `en_cours` → `resolu` / `rejete`) et **réponse écrite au client**.
- **Modération des avis** : **valider**, **masquer** (avis abusif retiré du public sans suppression),
  **réhabiliter** ou **supprimer**.
- Tableau de bord dédié (menu latéral, thème violet).

### Transverse
- **3 profils d'interface** avec un **bouton de changement de profil** (client ↔ réparateur).
- **« Se souvenir de moi »** : reconnexion automatique pendant 30 jours (jeton rotatif, empreinte SHA-256).
- Protection anti force brute, politique de mot de passe CNIL/RGPD, thème responsive (mobile).

---

## 📸 Captures d'écran

> *Section à compléter.* Pour ajouter des images :
> 1. lance le site (`cd code` puis `python app.py`, puis `http://127.0.0.1:5000/index.php?route=accueil`) ;
> 2. prends des captures d'écran et place-les dans `docs/captures/` ;
> 3. insère-les ici, par exemple :
>
> ```markdown
> | Accueil | Tableau de bord réparateur | Carte |
> |---|---|---|
> | ![Accueil](docs/captures/accueil.png) | ![Dashboard](docs/captures/dashboard.png) | ![Carte](docs/captures/carte.png) |
> ```
>
> Écrans utiles : accueil (hero + photos), fiche service avec avis, carte Leaflet,
> tableau de bord du réparateur, tableau de bord du modérateur (comptes / services / signalements),
> formulaire de connexion (case « se souvenir de moi »).

---

## 🏗 Architecture

Le projet suit le patron **MVC** avec un **dispatcher unique Flask** : toutes les URLs
passent par `/` ou `/index.php` avec `?route=…`, exactement comme l'application PHP d'origine.

```
Navigateur : index.php?route=carte
        │
        ▼
code/app.py                 ← DISPATCHER UNIQUE : table ROUTES (37 routes)
        │  « carte » → controllers.home.index / carte()
        ▼
code/controllers/           ← CONTRÔLEUR : vérifie, décide, appelle le modèle, rend la vue
        │
        ▼
code/models/                ← MODÈLE : tout le SQL (PyMySQL, requêtes paramétrées), aucun HTML
        │
        ▼
code/templates/             ← VUE : gabarits Jinja2 (échappement auto), aucun SQL
        │
        ▼
HTML → navigateur
```

**Les 3 rôles du dispatcher (`app.py`) :** restaurer la session/cookie et vérifier la suspension
(`before_request`), associer chaque `?route=` à un couple `(module, fonction)`, appeler le
contrôleur ; les inconnues renvoient un `404` sans lever d'erreur 405.

### Deux types de mise en page

| Layout | Utilisé pour | Rendu |
|---|---|---|
| `header` (défaut) | pages publiques | barre de navigation en haut + `<main class="container">` |
| `sidebar` | tous les tableaux de bord | **menu latéral gauche** + contenu, coloré selon le profil |

Le choix se fait via le 4ᵉ paramètre de `controllers.base.render()` :

```python
return c.render("profil/index", {...}, "Mon profil", "sidebar")
```

`templates/layout/base.html` ouvre la page, affiche le flash unique, inclut `layout/sidebar.html`
si `layoutSidebar`, puis inclut le gabarit demandé (`view_path`) et `layout/footer.html`.

### Points techniques notables

- **Flask sans Blueprint** : `app.add_url_rule("/", ...)` et `("/index.php", ...)` en `GET`/`POST`
  délèguent à `dispatch()` ; `static_url_path="/assets"` sert `static/{css,img,uploads}`.
- **Connexion MySQL unique** : `core/db.py:get()` (PyMySQL `DictCursor`, `utf8mb4`, `autocommit`),
  helpers `query()` / `one()` / `scalar()` / `execute()` / `transaction()`.
- **Garde du mot secret centralisée** dans `controllers/base.py:render()` (sauf `creerMotSecret`
  et `deconnexion`) : impossible d'ouvrir une autre page avant de l'avoir défini.
- **Profil actif** : `core/auth.py:role_actif()` / `set_role_actif()` ; un compte multi-rôles
  change de vue d'un clic, mémorisé en session Flask.
- **Filtres Jinja2** (`date_fr`, `date_fr_court`, `euros`, `etiles`, `libelle_statut`, `nl2br`,
  `tronquer`) et helpers de gabarit reproduisant les fonctions PHP d'origine.
- **Thème par profil** : variables CSS pilotées par `body[data-role]`
  (client = bleu, réparateur = vert, modérateur = violet) ; le site public reste vert.

---

## 🗄 Base de données

11 tables InnoDB, modèle **à spécialisation** (supertype + tables de rôles).

```
utilisateur (identité, mdp/mot secret hashés, blocages, trace CGU, statut_compte)
   ├── client      ──┐  rôles (id_utilisateur = PK/FK, ON DELETE CASCADE)
   ├── reparateur  ──┤  + entreprise, SIRET, latitude / longitude
   └── moderateur  ──┘
service (reparateur_id) ──► reservation (client_id, service_id)
                                   ├── devis        (description_intervention, main_oeuvre,
                                   │                 cout_pieces, delai_jours, remarque, statut)
                                   ├── paiement     (reservation_id UNIQUE → 1 paiement max)
                                   ├── avis         (UNIQUE + CHECK note 1-5, statut en_attente/valide/masque)
                                   └── signalement  (statut ouvert/en_cours/resolu/rejete,
                                                     reponse, date_reponse)

auth_remember (« se souvenir de moi » : user_id, token_hash, expires_at)
```

Contraintes notables : `ENUM` pour les statuts, `UNIQUE` sur `email` et sur `reservation_id`
(paiement / avis), `CHECK (note BETWEEN 1 AND 5)`, `DECIMAL(6,2)` pour les montants,
`DECIMAL(10,7)` pour latitude/longitude, `ON DELETE CASCADE` sur toutes les clés étrangères.

- Installation neuve : [`base-de-donnees/fairepair_bdd.sql`](base-de-donnees/fairepair_bdd.sql)
  (**schéma seul — aucune donnée**, doublon `signalement` corrigé).
- Base déjà existante : exécuter une fois
  [`base-de-donnees/migration_python.sql`](base-de-donnees/migration_python.sql)
  (`statut_compte`, `signalement.reponse`/`date_reponse`, `avis.statut`).
- Nettoyage avant soutenance : `base-de-donnees/nettoyage_soutenance.sql`.

---

## 🛠 Installation

### Prérequis
- **Python ≥ 3.10** (testé sur 3.12)
- **MySQL ≥ 8 / MariaDB ≥ 10** (XAMPP ou service système, sur `127.0.0.1:3306`)
- Un navigateur moderne

### 1. Installer les dépendances Python

```powershell
pip install -r requirements.txt
```

Dépendances : `Flask`, `PyMySQL`, `bcrypt`, `Pillow`.

### 2. Créer ou migrer la base de données

```powershell
# Installation neuve (schéma seul)
mysql -u root -p < base-de-donnees/fairepair_bdd.sql
# ou, sur une base déjà peuplée par l'ancienne version :
mysql -u monuser -pmonmotdepasse fairepair < base-de-donnees/migration_python.sql
```

### 3. Configurer l'application

Édite `code/config.py` (seul fichier de configuration) :

```python
DB_HOST = "127.0.0.1"
DB_PORT = 3306
DB_NAME = "fairepair"
DB_USER = "monuser"
DB_PASS = "monmotdepasse"
STRIPE_SECRET_KEY = ""     # « sk_test_… » = vrai Checkout ; vide = paiement simulé
CGU_VERSION = "1.0"
```

> ⚠️ **Ne commitez jamais une clé Stripe réelle** dans Git : laissez `STRIPE_SECRET_KEY = ""`.

### 4. Lancer le site

```powershell
cd code
python app.py
```

Puis ouvre <http://127.0.0.1:5000/index.php?route=accueil> (ou `http://127.0.0.1:5000/`).

> Sur Windows avec XAMPP, si MySQL n'est pas démarré :
> `C:\xampp\mysql\bin\mysqld.exe --defaults-file=C:\xampp\mysql\bin\my.ini`.

### 5. Créer un premier compte

1. **« Créer un compte »** → accepter les CGU (obligatoire) → définir un **mot secret** (obligatoire).
2. **Mon profil → Devenir réparateur** → renseigner entreprise, SIRET, latitude / longitude.

---

## 🧪 Comptes de démonstration

Le script SQL ne contient **aucune donnée** (les comptes se créent via l'application, pour
respecter la maquette et la trace de consentement). Voici les comptes utilisés lors des essais :

| Rôle | Email | Mot de passe | Mot secret |
|---|---|---|---|
| Client | `client@test.fr` | `Client123!` | `soleil` |
| Réparateur (Marc, Paris) | `reparateur@test.fr` | `Reparateur123!` | `velo2026` |
| Réparateur (Thomas, Lyon) | `thomas@test.fr` | `Secret123!` | — |
| Modérateur (Laura) | `moderateur@test.fr` | `Moderateur123!` | `aura2026` |

> `reparateur@test.fr` possède les rôles **client + réparateur** : c'est le compte à utiliser
> pour démontrer le **bouton de changement de profil**. Pour attribuer le rôle modérateur à un
> compte de test : `INSERT INTO moderateur (id_utilisateur) VALUES (…);`.

---

## 🔐 Sécurité

| Risque | Mesure mise en place |
|---|---|
| Injection SQL | **requêtes paramétrées** partout (`%s` + tuple de paramètres PyMySQL) |
| XSS | **échappement automatique Jinja2** + filtre `nl2br` sécurisé (`markupsafe.escape`) |
| Mots de passe / mot secret | **bcrypt** (`core/helpers.py`) — compatible `$2y$` PHP / `$2b$` Python, jamais en clair |
| Force brute (connexion) | 5 échecs → **blocage 15 min** (`tentatives_connexion`, `blocage_jusqua`) |
| Force brute (mot secret) | **3 échecs** → blocage 15 min (changement **et** récupération) |
| Énumération de comptes | message d'erreur identique (« Email ou mot secret incorrect ») |
| Fichiers piégés | `gerer_upload()` : extension + type MIME + en-tête réel vérifié par **Pillow** + 2 Mo + nom regénéré |
| Contrôle d'accès | gardes `require_login` / `require_reparateur` / `require_moderateur` **+** propriétaire vérifié dans le SQL |
| Compte suspendu | déconnexion immédiate en `before_request`, refus login / reset / cookie mémorisé |
| Vol de cookie | cookie `HttpOnly` + `SameSite=Lax` (+ `Secure` en HTTPS) |
| Reconnexion automatique | seul le **SHA-256** du jeton est stocké, **rotation** à chaque usage |
| Données bancaires | jamais stockées : la carte est saisie sur la page hébergée par Stripe, ou le paiement est simulé |
| RGPD | CGU acceptées **tracées** (`cgu_acceptee_at`, `cgu_version`) |

---

## 📁 Structure du projet

```
Fair'repair/
├── base-de-donnees/
│   ├── fairepair_bdd.sql        ← schéma complet (11 tables, sans données)
│   ├── migration_python.sql     ← ALTER pour une base existante
│   └── nettoyage_soutenance.sql ← supprime les comptes de démonstration
├── code/
│   ├── app.py                   ← ★ dispatcher Flask (37 routes, / et /index.php)
│   ├── config.py                ← MySQL, Stripe, CGU, cookie (SEUL fichier de config)
│   ├── core/                    ← db.py, auth.py, helpers.py, stripe_gateway.py
│   ├── controllers/             ← 13 contrôleurs (base, auth, home, page, profil, service,
│   │                              reservation, devis, paiement, avis, signalement,
│   │                              reparateur, moderateur)
│   ├── models/                  ← 10 modèles : tout le SQL paramétré
│   ├── templates/               ← 32 gabarits Jinja2 (layout/, home/, auth/, …)
│   └── static/                  ← servi sur /assets : css/style.css, img/, uploads/
├── tests/
│   └── verifier.py              ← 137 contrôles bout en bout sur MySQL réel
├── docs/                        ← cahier des charges, diagrammes
├── README.md                    ← présentation du projet (cette page)
├── README-PYTHON.md             ← démarrage rapide de la version Python
├── GUIDE-CODE.md                ← explication détaillée du code Python, fichier par fichier
├── CONTEXTE-PROJET.md           ← contexte / état d'avancement / consignes
└── requirements.txt             ← Flask, PyMySQL, bcrypt, Pillow
```

---

## ✅ Vérification

```powershell
python tests/verifier.py
```

Le script compile les 32 gabarits, vérifie les 37 routes et exécute **137 contrôles bout en bout
sur la base MySQL réelle** (tous les parcours client / réparateur / modérateur, dont suspension
de compte, modification de réservation, réponse aux signalements, masquage d'avis, supervision
des services). Les comptes `*@test.fr` sont nettoyés au démarrage et à la fin.

---

## 🔀 Versionnement (Git)

- Dépôt : `https://github.com/roytitli-pro/Fairepair` · branche `main`.
- Le remote `origin` est configuré en SSH (`git@github.com:roytitli-pro/Fairepair.git`) ;
  si la clé SSH n'est pas reconnue sur une machine, pousser en HTTPS :
  `git push https://github.com/roytitli-pro/Fairepair.git main`.
- Commits explicites (`feat:`, `fix:`, `docs:`, `refactor:`) ; `.gitignore` exclut fichiers
  système, `__pycache__`, photos envoyées (`code/static/uploads/`) et logs.

> ⚠️ Ajouter les fichiers **explicitement** (`git add -- <chemins>`) pour éviter de committer
> des documents de travail non liés. En cas d'erreur : `git log --oneline` puis
> `git checkout <commit> -- <fichier>`.

---

## 🚀 Pistes d'évolution

- Envoi d'un e-mail avec un lien de réinitialisation (le flux « mot secret » le remplace aujourd'hui).
- Pagination et tri des avis / signalements / comptes.
- Géocodage automatique à partir de l'adresse du réparateur.
- Tests unitaires complémentaires sur la politique de mot de passe et les gardes d'accès.
- Export PDF de la facture / du devis.
- Notifications (e-mail / SMS) lors du passage au statut « confirmée ».
- Hébergement de la version Python (**à définir**) et support de présentation / soutenance.

---

## 🙏 Crédits

- **Photos** (licences libres, créditées dans le pied de page du site) :
  « Road cycling – riding a bike on the road » et « Bike workshop – bicycle repair shop »
  © Alextredz — CC BY-SA (Wikimedia Commons) ; « Green city bike & brown leather bag »
  © Jens Rost — CC BY-SA 2.0 (Flickr).
- **Carte** : Leaflet (BSD-2) + tuiles © les contributeurs d'OpenStreetMap (ODbL).
- **Logo** : icône vélo en SVG, dessinée pour le projet.
- **Paiement** : Stripe Checkout — utilisé **uniquement en mode test** (carte fictive
  `4242 4242 4242 4242`).

---

## 📄 Licence

Projet scolaire — **aucune licence publique** (aucun fichier `LICENSE`).
Code écrit de zéro, sans ORM, dans le cadre d'une évaluation BTS SIO SLAM.
