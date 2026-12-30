# Fair'repair — Contexte projet (pour les sessions OpenCode)

> Document de référence chargé automatiquement dans les sessions OpenCode ouvertes dans ce dossier.
> 📖 **Guide du code** : `GUIDE-CODE.md` explique en détail tout le code Python (MVC, fichiers, SQL, sécurité, parcours).
> 📄 **Présentation** : `README.md` ; **démarrage rapide** : `README-PYTHON.md`.
> Dernière mise à jour : 30/12/2026 — **version Python/Flask complète (cahier des charges 100 %)**.

## ⚠️ Deux dossiers à ne pas confondre

| Dossier | Rôle |
|---|---|
| `~/Documents/Fair'repair` | **dossier de TRAVAIL et dépôt Git (`main`)** : contient la version **Python/Flask** dans `code/`. C'est celui qu'on édite et qu'on commite. |
| `~/Documents/Fair'repair-rendu` | **copie de sécurité de l'ancienne version PHP** (`code/` PHP), snapshot figé hors du dépôt actif. Ne jamais y écrire. |

Le dépôt GitHub `https://github.com/roytitli-pro/Fairepair` contient **la version Python**.
`origin` est configuré en SSH (`git@github.com:roytitli-pro/Fairepair.git`) ; si l'authentification
SSH échoue (`Host key verification failed`), pousser en HTTPS :
`git push https://github.com/roytitli-pro/Fairepair.git main`.

## Le projet en une phrase

**Fair'repair** est le projet de BTS SIO SLAM : une **plateforme web de mise en relation entre
cyclistes et réparateurs de vélos à domicile**, inspirée du cahier des charges d'une startup
fictive parisienne. Elle est désormais développée en **Python 3 + Flask** sur la base MySQL
d'origine, en conservant les URLs `index.php?route=…`, le CSS et les assets.

## Stack technique

- **Python 3.12 + Flask 3** (MVC maison, **sans ORM** et sans Blueprint) : `app.py` assure le
  dispatch de 37 routes sur `/` et `/index.php` (`GET` + `POST`).
- **MySQL / MariaDB** (`fairepair`, utf8mb4, `127.0.0.1:3306`) via **PyMySQL** (`DictCursor`,
  connexion unique dans `core/db.py`, requêtes exclusivement paramétrées).
- **Jinja2** : 32 gabarits, échappement automatique, layout `base.html` + `sidebar.html`,
  filtres `date_fr`, `euros`, `etiles`, `nl2br`, `tronquer`, `libelle_statut`.
- **bcrypt** (`core/helpers.py`) : compatible `$2y$` PHP / `$2b$` Python ; mot de passe et mot secret
  toujours hashés.
- **Pillow** : validation de l'en-tête réel des images uploadées ; **urllib** pour Stripe Checkout
  (mode test, sans SDK).
- **Front** : `code/static/css/style.css` (691 lignes, thème vert écolo, 3 couleurs de dashboard
  selon `body[data-role]`), Leaflet + OpenStreetMap sur la carte.
- Dépendances : `requirements.txt` (`Flask`, `PyMySQL`, `bcrypt`, `Pillow`).

## Organisation des fichiers

```
Fair'repair/
├── docs/                      ← Cahier_des_charges_Fairepair.docx, Fairepair.pdf, usecase_fairepair.drawio
├── base-de-donnees/
│   ├── fairepair_bdd.sql      ← schéma à jour (11 tables, sans données, doublon signalement corrigé)
│   ├── migration_python.sql   ← ALTER à exécuter une fois sur une base déjà peuplée
│   └── nettoyage_soutenance.sql
├── code/                      ← L'application Python/Flask
│   ├── app.py                 ← dispatcher : table ROUTES (37), before_request (restore + suspension),
│   │                            after_request (cookies), / et /index.php
│   ├── config.py              ← DB_HOST/PORT/NAME/USER/PASS, STRIPE_SECRET_KEY, CGU_VERSION, cookie
│   ├── core/                  ← db.py, auth.py, helpers.py, stripe_gateway.py
│   ├── controllers/           ← 13 modules : base, auth, home, page, profil, service, reservation,
│   │                            devis, paiement, avis, signalement, reparateur, moderateur
│   ├── models/                ← 10 modules : utilisateur, service, reservation, devis, paiement,
│   │                            avis, signalement, reparateur, auth_remember (+ __init__.py)
│   ├── templates/             ← 32 gabarits Jinja2 dont layout/{base,sidebar,footer}.html
│   └── static/                ← servi sur /assets : css/style.css, img/, uploads/
├── tests/verifier.py          ← 137 contrôles bout en bout sur MySQL réel
├── README.md                  ← présentation
├── README-PYTHON.md           ← démarrage rapide Python
├── GUIDE-CODE.md              ← explication détaillée du code
├── requirements.txt
└── .gitignore                 ← __pycache__, fichiers système, uploads/, logs
```

## Table des 37 routes (`code/app.py`)

| Groupe | Routes |
|---|---|
| Public | `accueil` (ou `""`), `cgu`, `carte`, `service&id=`, `reparateurProfil&id=` |
| Navigation | `dashboard`, `basculerProfil&role=` |
| Authentification | `connexion`, `inscription`, `deconnexion`, `motDePasseOublie`, `creerMotSecret` |
| Profil | `profil` |
| Client | `reservationNouvelle&service_id=`, `mesReservations`, `reservationModifier&id=`, `reservationAnnuler&id=` |
| Devis / paiement / avis / signalement | `devis&reservation_id=`, `devisRepondre`, `paiement&reservation_id=`, `paiementValidation`, `avis&reservation_id=`, `signalement&reservation_id=` |
| Réparateur | `reparateurAccueil`, `ajouterService`, `mesServices`, `editerService&id=`, `mesGains`, `mesAvis` |
| Modérateur | `moderateurAccueil`, `moderateurUtilisateurs`, `moderateurUtilisateurAction`, `moderateurServices`, `signalements`, `signalementDetail&id=`, `avisModeration` |

Toutes les URLs restent de la forme `index.php?route=…` pour la compatibilité avec la maquette,
le CSS et les liens existants.

## Accès en local (tests)

- **Démarrer MySQL (Windows / XAMPP)** :
  `C:\xampp\mysql\bin\mysqld.exe --defaults-file=C:\xampp\mysql\bin\my.ini`
- **Lancer l'application** :
  ```powershell
  cd "C:\Users\royro\OneDrive\Documents\Fair'repair\code"
  python app.py
  ```
  → `http://127.0.0.1:5000/index.php?route=accueil`
- **Vérification complète** :
  `python "C:\Users\royro\OneDrive\Documents\Fair'repair\tests\verifier.py"`
  (compile les 32 gabarits, vérifie les 37 routes, exécute 137 contrôles sur la base MySQL réelle ;
  supprime les comptes `*@test.fr` au début et à la fin).
- **Comptes de test utilisés historiquement** (`base-de-donnees/fairepair_bdd.sql` est sans données) :
  - `client@test.fr` / `Client123!` — mot secret `soleil` (Rose)
  - `reparateur@test.fr` / `Reparateur123!` — mot secret `velo2026` (Marc, Paris, **double rôle client + réparateur** pour la démo de bascule)
  - `thomas@test.fr` / `Secret123!` (Thomas, Lyon, pour la carte)
  - `moderateur@test.fr` / `Moderateur123!` — mot secret `aura2026` (Laura)
  - Pour donner le rôle modérateur à un compte de test : `INSERT INTO moderateur (id_utilisateur) VALUES (…);`.

## Modèle de données (`fairepair_bdd.sql` — 11 tables à jour)

Spécialisation : `utilisateur` (id, prenom, nom, adresse NULL, code_postal NULL, ville NULL,
email UNIQUE, telephone NULL, mot_de_passe hashé, **mot_secret hashé**, date_creation,
**tentatives_connexion**, **blocage_jusqua**, **tentatives_secret**, **blocage_secret_jusqua**,
**cgu_acceptee_at**, **cgu_version**, **statut_compte** ENUM('actif','suspendu'))
→ tables `client`, `reparateur`, `moderateur` (PK = FK vers `utilisateur.id`, `ON DELETE CASCADE`).
**Un compte peut être client ET réparateur (double rôle)**.

| Table | Clés étrangères / contraintes clés |
|---|---|
| `reparateur` | infos entreprise : `nom_entreprise`, `siret` (14 chiffres), `description_pro`, `latitude`/`longitude` DECIMAL(10,7) |
| `service` | `reparateur_id` ; titre, description, tarif DECIMAL(6,2), rayon (km), image |
| `reservation` | `client_id`, `service_id` ; statut ENUM(en_attente/confirmee/annulee/terminee) ; adresse + date |
| `devis` | `reservation_id` ; `description_intervention`, `main_oeuvre`, `cout_pieces`, `delai_jours`, `remarque`, `statut` |
| `paiement` | `reservation_id` **UNIQUE** ; montant, moyen_paiement ENUM(carte/especes/virement), statut |
| `avis` | `reservation_id` **UNIQUE** ; note 1–5 (CHECK), `moderateur_id`, `statut` ENUM(en_attente/valide/masque) |
| `signalement` | `reservation_id`, `client_id`, `moderateur_id`, `reponse`, `date_reponse` ; statut ENUM(ouvert/en_cours/resolu/rejete) |
| `auth_remember` | `user_id`, `token_hash` CHAR(64), `expires_at` : seul le SHA-256 du jeton est stocké |

**À retenir pour la soutenance :**
- « 1 paiement / 1 avis maximum par réservation » = contrainte `UNIQUE` en base.
- L'inscription crée toujours un compte **client**, trace les CGU et connecte ; le **mot secret est
  obligatoire** avant toute autre page (garde centralisée dans `controllers/base.py:render()`).
- **Passage client → réparateur** depuis le profil (`devenir_reparateur`) : la ligne `client` est
  conservée (double rôle) ; la bascule de profil est gérée par `core/auth.py:role_actif()`.
- **Récupération du mot de passe par mot secret** (`motDePasseOublie`) : message générique
  anti-énumération ; 3 échecs → blocage 15 min ; 5 échecs de connexion → blocage 15 min.
- **Politique de mot de passe CNIL/RGPD** : 8–72 caractères, majuscule, minuscule, chiffre, spécial.
- **CGU obligatoires + consentement tracé** (art. 7 RGPD) : `cgu_acceptee_at`, `cgu_version`.
- **« Se souvenir de moi »** : cookie 30 jours `HttpOnly`/`SameSite=Lax`(+`Secure` HTTPS), jeton
  64 hex, empreinte SHA-256 en base, rotation à chaque usage, appliqué en `after_request`.
- **Modération complète** : comptes suspendus immédiatement déconnectés (session, login, reset,
  cookie), supervision/retrait des services, réponse aux signalements, avis validés/masqués
  (seuls les avis `statut='valide'` sont publics et comptés dans les moyennes).

## État d'avancement

**✅ Terminé**
- Cahier des charges (`docs/Cahier_des_charges_Fairepair.docx`, `Fairepair.pdf`) : 2.1 client,
  2.2 réparateur, 2.3 modérateur ; MCD + MLD + MPD ; `usecase_fairepair.drawio`.
- Base MySQL 11 tables, script neuf corrigé + `migration_python.sql` appliqué sur la base live.
- Portage complet PHP → Python/Flask : 13 contrôleurs, 10 modèles, 32 gabarits Jinja2, CSS et
  assets conservés, 37 routes, URLs `index.php?route=…` inchangées.
- **Toutes les fonctionnalités du cahier des charges** : auth/rôles/mot secret/CGU, réservations
  avec **modification en cours**, devis, paiement simulé ou Stripe, avis, signalements,
  **gestion des comptes** (suspendre/réactiver/supprimer), **supervision des services**,
  **réponse aux signalements**, **masquage/réhabilitation d'avis**, **« Mes avis » réparateur**.
- Sécurité : bcrypt compatible `$2y$`, requêtes paramétrées, échappement Jinja2, anti force brute,
  upload contrôlé par Pillow, gardes de rôle + propriétaire, rotation du cookie mémorisé.
- Documentation Python à jour : `README.md`, `README-PYTHON.md`, `GUIDE-CODE.md`,
  `CONTEXTE-PROJET.md`.
- `tests/verifier.py` : **137 contrôles réussis, 0 échec** sur MySQL réel.
- Commits locaux portage + finition poussés sur GitHub (`main`).

**⏳ Hors périmètre code / à définir**
- **Hébergement** de la version Python (le cahier des charges indique « À définir » ; actuellement
  exécution locale uniquement sur `127.0.0.1:5000`).
- **Support de présentation / soutenance** (`.pptx`/`.odp`) : aucun diaporama dans le dépôt.
- Captures d'écran à ajouter dans `docs/captures/` pour la section dédiée du `README.md`.
- Nettoyage final avant soutenance : `base-de-donnees/nettoyage_soutenance.sql` puis recréation
  des comptes de démonstration via l'application.

## Consignes si tu continues ce projet

- Garde le **style MVC Python** : SQL uniquement dans `code/models/`, entrées `request` et décisions
  dans `code/controllers/`, affichage dans `code/templates/` (Jinja2, échappement auto).
- Nouvelle page = nouvelle entrée dans `ROUTES` (`code/app.py`) → fonction dans un contrôleur →
  gabarit dans `templates/` rendu via `c.render(..., layout='header'|'sidebar')`.
- Liens internes via `h.url('route', {...})` ou `url('route', {...})` dans Jinja2 ; cookies
  mémorisés applicables via `g.cookies_to_set` / `g.cookies_to_delete` puis `h.apply_cookies`.
- Toutes les requêtes SQL sont **paramétrées** (`%s` + tuple), jamais de concaténation de valeurs.
- Tester avec `python tests/verifier.py` avant de valider ; nettoyer les comptes `*@test.fr`.
- **Git** : utiliser `git add` **explicite par chemin** (ne pas `git add -A` si des documents de
  travail non liés sont modifiés) ; ne jamais committer `STRIPE_SECRET_KEY` réelle.
