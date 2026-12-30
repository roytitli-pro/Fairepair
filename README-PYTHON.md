# Fair'repair 🚲 — Version Python / Flask

Application web de mise en relation entre cyclistes et réparateurs de vélos (BTS SIO SLAM),
portée du PHP vers **Python 3 + Flask** en conservant la base **MySQL** existante, les URLs
`index.php?route=…`, les 691 lignes de CSS et les assets d'origine.

> L'ancienne version PHP est conservée intacte dans `Fair'repair-rendu\code`.
> Toute la documentation (`README.md`, `README-PYTHON.md`, `GUIDE-CODE.md`,
> `CONTEXTE-PROJET.md`) décrit désormais la version Python/Flask ; cette page est le
> démarrage rapide du portage.

## Démarrage

```powershell
pip install -r requirements.txt
# MySQL/XAMPP doit être démarré (127.0.0.1:3306, base fairepair, monuser / monmotdepasse)
cd code
python app.py
```

L'application est alors disponible sur `http://127.0.0.1:5000/index.php?route=accueil`
(et `/`).

### Base de données

- Installation neuve : importer `base-de-donnees/fairepair_bdd.sql` (doublon `signalement` corrigé).
- Base existante (déjà peuplée) : exécuter `base-de-donnees/migration_python.sql` une fois :
  - `utilisateur.statut_compte` (suspension des comptes),
  - `signalement.reponse` + `date_reponse` (réponse du modérateur),
  - `avis.statut` (`en_attente` / `valide` / `masque`).
- Paramètres de connexion dans `code/config.py` ; clé Stripe `STRIPE_SECRET_KEY` vide
  → paiement simulé (`carte` / `especes` / `virement`), renseignée → tunnel Stripe Checkout.

## Architecture MVC

```
code/
├── app.py                  # dispatch des 37 routes sur / et /index.php
├── config.py               # MySQL, Stripe, CGU, cookie « se souvenir de moi »
├── core/                   # db.py (PyMySQL), auth.py, helpers.py, stripe_gateway.py
├── controllers/            # 13 contrôleurs (base, auth, home, page, service, profil,
│                           #   reservation, devis, paiement, avis, signalement,
│                           #   reparateur, moderateur)
├── models/                 # 10 modèles : tout le SQL est paramétré ici
├── templates/              # 32 gabarits Jinja2 + layout/base.html + layout/sidebar.html
└── static/                 # servi sur /assets (css, img, uploads)
```

## Fonctionnalités (cahier des charges complet)

**Client** : inscription (CGU tracées), connexion, mot secret obligatoire et récupération du
mot de passe, « se souvenir de moi », profil, passage réparateur, liste des services,
carte Leaflet + profils publics, réservation, **modification ou annulation d'une demande en
cours**, devis (acceptation/refus), paiement simulé ou Stripe, signalement, avis 1–5 sur
réservation terminée.

**Réparateur** : rendez-vous (devis obligatoire avant confirmation, refus, annulation,
terminaison), création/modification/suppression de services avec upload d'image sécurisé,
gains, **avis reçus avec leur statut de modération**.

**Modérateur** : tableau de bord, **gestion des comptes** (consulter/filtrer, suspendre,
réactiver, supprimer ; blocage immédiat de la session, du login, du reset par mot secret et
du cookie mémorisé), **supervision des services** (liste et retrait), **traitement des
signalements avec réponse au client**, **modération des avis** (valider, masquer,
réhabiliter, supprimer).

## Sécurité

- Mots de passe et mot secret hachés **bcrypt** (compatibles `$2y$` PHP / `$2b$` Python).
- Requêtes SQL exclusivement paramétrées via PyMySQL.
- 5 échecs de connexion / 3 échecs de mot secret → blocage 15 minutes.
- Garde d'accès par rôle (`require_login`, `require_reparateur`, `require_moderateur`) et
  par propriétaire (`client_id`, `reparateur_id`) sur toutes les écritures.
- Aucune donnée bancaire stockée ; jetons « se souvenir de moi » stockés uniquement en
  SHA-256, cookie `HttpOnly` / `SameSite=Lax` / `Secure` en HTTPS, rotation à chaque usage.
- Upload contrôlé par extension, MIME, taille (2 Mo) et en-tête image réel (Pillow).
- Signalements visibles uniquement par leur auteur et les modérateurs.

## Vérification

```powershell
python tests/verifier.py
```

Le script compile les 32 gabarits, vérifie les 37 routes et exécute **137 contrôles bout en
bout sur la base MySQL réelle** (tous les parcours client / réparateur / modérateur, y compris
suspension de compte, modification de réservation, réponse aux signalements, masquage
d'avis et supervision des services). Les comptes de test `*@test.fr` sont supprimés au
démarrage et à la fin.
