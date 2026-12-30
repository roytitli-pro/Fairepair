# Fair'repair — Guide du code (version Python / Flask)

> Document pédagogique : il explique **tout le code** de l'application, fichier par fichier,
> pour comprendre ce qui a été écrit et savoir le présenter en soutenance.
> Version Python/Flask — 29 fichiers Python (2 851 lignes) + 32 gabarits Jinja2 + 691 lignes de CSS + 11 tables.

---

## 1. L'application en une phrase

Fair'repair met en relation des **clients** qui veulent faire réparer leur vélo et des
**réparateurs** qui proposent leurs services. Un **modérateur** arbitre (comptes, services,
avis et signalements). C'est une application web **Python 3 + Flask**, en **MVC**, sans ORM,
avec une base de données **MySQL/MariaDB** conservée du projet d'origine.

---

## 2. Faire tourner le site (à faire avant de tester)

**1. Démarrer MySQL / MariaDB** (sur `127.0.0.1:3306`) :

```powershell
# Windows avec XAMPP :
C:\xampp\mysql\bin\mysqld.exe --defaults-file=C:\xampp\mysql\bin\my.ini
# Linux : sudo systemctl start mariadb
```

**2. Vérifier la base :**

```bash
mysql -h 127.0.0.1 -P 3306 -u monuser -pmonmotdepasse fairepair -e "SELECT 1;"
```

**3. Installer les dépendances et lancer Flask** (depuis le dossier `Fair'repair/`) :

```powershell
pip install -r requirements.txt
cd code
python app.py
```

**4. Ouvrir** <http://127.0.0.1:5000/index.php?route=accueil>

> Flask sert le dossier `code/static` sur l'URL `/assets` : les liens `assets/css/style.css`,
> `assets/img/…` et `assets/uploads/…` restent identiques à ceux de la version PHP.
> Le port est fixé dans `app.py` (`app.run(host="127.0.0.1", port=5000, debug=True)`).

**Vérification complète :** `python tests/verifier.py` (137 contrôles sur la base réelle).

**Comptes de démonstration** (à créer via l'application si la base est vide) :

| Rôle | Email | Mot de passe | Mot secret |
|---|---|---|---|
| Client | `client@test.fr` | `Client123!` | `soleil` |
| Réparateur (Marc, Paris) | `reparateur@test.fr` | `Reparateur123!` | `velo2026` |
| Réparateur (Thomas, Lyon) | `thomas@test.fr` | `Secret123!` | — |
| Modérateur (Laura) | `moderateur@test.fr` | `Moderateur123!` | `aura2026` |

---

## 3. L'architecture MVC : le principe

**MVC = Modèle – Vue – Contrôleur.** L'idée est de séparer trois responsabilités :

| Couche | Rôle | Dans notre projet | Exemple |
|---|---|---|---|
| **Modèle** (Model) | Parler à la base de données | `code/models/*.py` | `service.tous_avec_reparateur()` |
| **Vue** (View) | Afficher du HTML | `code/templates/**/*.html` | `home/index.html` |
| **Contrôleur** (Controller) | Répondre à une demande : vérifier, décider, appeler le modèle, choisir la vue | `code/controllers/*.py` | `home.carte()` |

**Le cycle complet d'une requête** (exemple : l'utilisateur clique sur « Carte ») :

```
1. Le navigateur demande : index.php?route=carte
                │
2. app.py  ← DISPATCHER UNIQUE ( Flask : / et /index.php, GET + POST )
   @app.before_request : auth.restore() + contrôle compte suspendu
   regarde ROUTES : "carte" → (controllers.home, "carte")
                │
3. controllers/home.py:carte()  ← CONTRÔLEUR
   vérifie les droits (page publique : rien à vérifier)
   appelle les modèles : quels réparateurs sont géolocalisés ?
                │
4. models/reparateur.py + models/service.py  ← MODÈLES
   exécutent du SQL via core/db.py et renvoient des listes de dicts
                │
5. controllers/base.py:render('home/carte', {...}, 'Carte')
   → vérifie la garde du mot secret, prépare le contexte Jinja2,
     choisit le layout (header ou sidebar), dépile le flash
                │
6. templates/layout/base.html + templates/home/carte.html  ← VUES
   échappement automatique Jinja2, aucun SQL
                │
7. @app.after_request pose les cookies en attente → HTML → navigateur
```

**Règle d'or** : une vue ne contient **jamais** de SQL, un modèle ne contient **jamais** de HTML,
un contrôleur ne fait **jamais** de mise en forme.

---

## 4. Arborescence : à quoi sert chaque fichier

```
Fair'repair/
├── base-de-donnees/
│   ├── fairepair_bdd.sql        ← schéma complet de la base (11 tables, sans données)
│   ├── migration_python.sql     ← ALTER pour migrer la base existante
│   └── nettoyage_soutenance.sql ← supprime les comptes de test *@test.fr
├── code/                        ← l'application Python/Flask
│   ├── app.py                   ← ★ dispatcher : table ROUTES (37 routes) + hooks Flask
│   ├── config.py                ← identifiants MySQL, Stripe, CGU, cookie (SEUL fichier de config)
│   ├── core/                    ← le moteur de l'application
│   │   ├── db.py                ← connexion PyMySQL unique + helpers SQL
│   │   ├── auth.py              ← session Flask : connexion, rôles, gardes d'accès
│   │   ├── helpers.py           ← url(), flash, cookie, mot de passe, upload sécurisé
│   │   └── stripe_gateway.py    ← appel à l'API Stripe (mode test, urllib sans SDK)
│   ├── controllers/             ← 13 contrôleurs (un module par domaine)
│   ├── models/                  ← 10 modèles (un module par table)
│   ├── templates/               ← les 32 gabarits Jinja2
│   │   └── layout/              ← base.html, sidebar.html, footer.html
│   └── static/                  ← servi sur /assets
│       ├── css/style.css        ← thème vert écolo (691 lignes)
│       ├── img/                 ← logo, favicon, photos
│       └── uploads/             ← photos des services envoyées par les réparateurs
├── tests/
│   └── verifier.py              ← 137 contrôles bout en bout sur MySQL réel
├── README.md, README-PYTHON.md, GUIDE-CODE.md, CONTEXTE-PROJET.md, requirements.txt
└── docs/                        ← cahier des charges, diagrammes
```

---

## 5. Le noyau (`app.py`, `core/`)

### 5.1 `app.py` — le dispatcher (110 lignes)

C'est le **seul point d'entrée**. Il crée l'application Flask, déclare la table des routes et
enregistre les deux URL d'entrée :

```python
app = Flask(__name__, static_folder=os.path.join(BASE_DIR, "static"), static_url_path="/assets")
app.secret_key = "fairrepair-session-cle-locale-2026"

ROUTES = {
    "accueil": (ctrl_home, "index"),
    "carte": (ctrl_home, "carte"),
    "connexion": (ctrl_auth, "connexion"),
    "reservationModifier": (ctrl_reservation, "modifier"),
    "moderateurUtilisateurs": (ctrl_moderateur, "utilisateurs"),
    # … 37 entrées au total
}

app.jinja_env.globals.update(ctrl_base.template_helpers())
app.jinja_env.filters.update(ctrl_base.filtres())

@app.before_request
def _avant_requete():
    auth.restore()
    route = request.args.get("route", "accueil")
    if route != "deconnexion" and auth.compte_suspendu():
        auth.logout()
        h.set_flash("error", "Votre compte est suspendu. Contactez l'équipe de modération.")
    g.current_route = route

def dispatch():
    entree = ROUTES.get(g.get("current_route", "accueil"))
    if entree is None:
        return "<h1>404 — Page introuvable</h1>…", 404
    module, action = entree
    return getattr(module, action)()

app.add_url_rule("/", "index", dispatch, methods=["GET", "POST"])
app.add_url_rule("/index.php", "index_php", dispatch, methods=["GET", "POST"])
```

**Les 3 rôles du dispatcher :**
1. restaurer la session depuis le cookie mémorisé, puis déconnecter immédiatement un compte suspendu ;
2. dire quelle fonction correspond à quelle URL (table `ROUTES`, 37 clés) ;
3. lancer la fonction, ou renvoyer `404` pour une route inconnue (jamais de 405).

### 5.2 `config.py` — la configuration (23 lignes)

Un seul fichier, sans variable d'environnement : `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`,
`DB_PASS`, `STRIPE_SECRET_KEY` (vide = simulation), `CGU_VERSION` (« 1.0 »), `CGU_DATE`,
`COOKIE_MEMORISE` (« fairrepair_memoire »).

### 5.3 `core/db.py` — la connexion à la base (81 lignes)

Pattern **singleton** : une seule connexion PyMySQL pour toute la requête, `DictCursor`,
`charset="utf8mb4"`, `autocommit=True`.

```python
def get():
    global _conn
    if _conn is None or not _conn.open:
        _conn = pymysql.connect(
            host=config.DB_HOST, port=config.DB_PORT, user=config.DB_USER,
            password=config.DB_PASS, database=config.DB_NAME,
            charset="utf8mb4", autocommit=True,
            cursorclass=pymysql.cursors.DictCursor,
        )
    return _conn

def query(sql, params=None): ...   # liste de dicts
def one(sql, params=None): ...     # premier dict ou None
def scalar(sql, params=None): ...  # première valeur
def execute(sql, params=None): ... # lastrowid
@contextmanager
def transaction(): ...             # begin / commit / rollback
```

- `DictCursor` : `one()` renvoie `{'id': 1, 'titre': '…'}` (pas de tuple indexé par numéro).
- Tous les modèles passent par ces helpers : **aucun `$pdo` ni connexion globale éparpillée**.
- `transaction()` est utilisée pour les écritures « tout ou rien » (ex. création d'un compte client
  + rôle `client` + trace CGU).

### 5.4 `core/auth.py` — la session et les droits (176 lignes)

| Fonction | Rôle |
|---|---|
| `check()` / `id()` | utilisateur connecté ? quel `user_id` ? (stockés dans `flask.session`) |
| `login(user_id, prenom)` | mémorise l'utilisateur, le rôle et le profil actif en session |
| `logout()` | vide la session + supprime le cookie et le jeton mémorisé |
| `restore()` | reconstruit la session depuis le cookie « se souvenir de moi » (+ rotation) |
| `user()` | relit l'utilisateur complet en base |
| `roles()` | **liste** des rôles : interroge `client`, `reparateur`, `moderateur` |
| `is_client()` / `is_reparateur()` / `is_moderateur()` | tests de rôle |
| `compte_suspendu()` | vrai si `utilisateur.statut_compte == 'suspendu'` |
| `mot_secret_defini()` | le compte a-t-il un mot secret ? (obligatoire) |
| `role_actif()` / `set_role_actif()` / `est_role_actif()` | profil affiché et bascule multi-rôles |
| `libelle_role()` / `libelle_role_court()` | libellés français des profils |
| `require_login()` / `require_reparateur()` / `require_moderateur()` | gardes : renvoient une `Response` de redirection ou `None` |

Point important : **un compte peut avoir plusieurs rôles** (client *et* réparateur). C'est pourquoi
`roles()` renvoie une liste et que la navigation du header boucle sur `mesRoles` / `rolesUtilisateur()`.

### 5.5 `controllers/base.py` — la base des contrôleurs (129 lignes)

Tous les contrôleurs sont des **modules de fonctions** qui utilisent `c` (= `controllers.base`) :

| Fonction | Rôle |
|---|---|
| `get()` / `post()` / `get_int()` / `param_int()` / `is_post()` | lecture de `request.args` / `request.form` |
| `flash()` | alias de `h.set_flash()` |
| `redirect(route, params)` | `h.redirect(h.url(route, params))` |
| `render(vue, donnees, titre_page, layout)` | garde mot secret + contexte commun + `render_template("layout/base.html")` |
| `template_helpers()` | expose `url`, `isLoggedIn`, `rolesUtilisateur`, `roleActif`, `CGU_VERSION`… à Jinja2 |
| `filtres()` | `date_fr`, `date_fr_court`, `euros`, `libelle_statut`, `nl2br`, `etiles`, `tronquer` |

`render()` est le point central du rendu :

```python
def render(vue, donnees=None, titre_page="", layout="header"):
    route_courante = g.get("current_route", "accueil")
    if (auth.check() and not auth.mot_secret_defini()
            and route_courante not in ("creerMotSecret", "deconnexion")):
        h.set_flash("error", "Pour sécuriser votre compte, définissez d'abord votre mot secret.")
        return redirect("creerMotSecret")
    contexte = dict(donnees or {})
    contexte.update(pageTitle=titre_page, layoutSidebar=(layout == "sidebar"),
                    flash=h.pop_flash(), view_path=vue + ".html",
                    routeCourante=route_courante, profilActif=auth.role_actif(),
                    mesRoles=auth.roles(), moi=h.current_user(), form_data=request.form, …)
    return render_template("layout/base.html", **contexte)
```

**Le message flash** : stocké dans `session["flash"]`, il survit à la redirection ; `render()` le
dépile avec `pop_flash()` et `base.html` l'affiche **une seule fois**.

### 5.6 `core/helpers.py` — les fonctions utilitaires (252 lignes)

| Fonction | Ce qu'elle fait |
|---|---|
| `url('service', {'id': 4})` | construit `index.php?route=service&id=4` ( URLs d'origine conservées ) |
| `absolute_url(chemin)` | URL absolue (requise par Stripe) |
| `redirect(chemin)` | `flask.redirect(chemin, code=302)` |
| `set_flash()` / `pop_flash()` | message unique en session |
| `definir_cookie_memorise()` / `supprimer_cookie_memorise()` / `lire_cookie_memorise()` / `apply_cookies()` | cookie « se souvenir de moi », appliqué en `after_request` |
| `valider_mot_de_passe(mdp)` | politique CNIL/RGPD : liste des non-conformités (8–72 caractères, majuscule, minuscule, chiffre, spécial) |
| `hash_password()` / `verify_password()` | **bcrypt** ; `verify_password` accepte `$2y$` (PHP) et `$2b$` (Python) |
| `hash_secret()` | empreinte SHA-256 normalisée de la réponse au mot secret |
| `gerer_upload(champ, errors)` | upload d'image sécurisé (voir §10) |
| `supprimer_fichier_upload(chemin)` | suppression d'image **confiée dans `static/uploads`** uniquement |
| `is_logged_in()`, `current_user()`, `est_client()`, `role_actif()`… | raccourcis vers `core.auth` |

### 5.7 `core/stripe_gateway.py` — paiement Stripe (mode test, 54 lignes)

Sans SDK : `urllib.request` vers `https://api.stripe.com/v1`, avec `Authorization: Bearer …`.

| Fonction | Rôle |
|---|---|
| `configuree()` | `bool(config.STRIPE_SECRET_KEY)` |
| `creer_session_checkout(nom, montant, url_succes, url_annulation)` | `POST /checkout/sessions`, montant en **centimes** (`round(montant * 100)`) |
| `session_payee(session_id)` | `GET /checkout/sessions/{id}` → `payment_status == "paid"` |
| `requete()` | appel HTTPS avec timeout 15 s, `None` en cas d'erreur |

Trois modes : clé vide → **simulation** (`carte` / `especes` / `virement`) ; clé `sk_test_…` valide →
**vrai tunnel Stripe Checkout** (carte de test `4242 4242 4242 4242`) ; clé invalide → message
propre « Impossible de contacter Stripe ». Le retour est toujours **vérifié côté serveur** avant
d'enregistrer le paiement.

### 5.8 « Se souvenir de moi » — le mécanisme

```
1. L'utilisateur coche la case et se connecte
        │
2. controllers/auth.py : auth_remember.creer() tire secrets.token_hex(32) → 64 hex
        │
3. Le JETON en clair part dans le cookie ; seule son EMPREINTE
   hashlib.sha256(jeton) est stockée dans auth_remember.token_hash
        │
4. @app.before_request (app.py) appelle auth.restore()
   ├ session déjà ouverte ?         → on ne fait rien
   ├ pas de cookie / format invalide ? → visiteur anonyme
   └ cookie présent
        ├ auth_remember.utilisateur_id_de(jeton) → None ? → cookie supprimé
        ├ utilisateur suspendu ? → jeton supprimé, cookie supprimé (refus)
        └ utilisateur actif → auth.login() = session reconstruite
                            → ROTATION : ancien jeton supprimé, nouveau émis
5. @app.after_request (h.apply_cookies) pose/efface les cookies demandés pendant la requête
```

**Pourquoi c'est sûr :** la base ne contient que `SHA-256(jeton)` ; le format du cookie est
validé par `re.fullmatch(r"[a-f0-9]{64}", valeur)` ; **rotation** à chaque auto-connexion ;
cookie `HttpOnly` + `SameSite=Lax` + `Secure` si HTTPS ; suppression à la déconnexion et si la
case n'est pas cochée.

Le modèle `models/auth_remember.py` expose 4 fonctions : `creer(user_id)`,
`utilisateur_id_de(jeton)`, `supprimer(jeton)`, `supprimer_tout(user_id)`.

---

## 6. Les modèles (`code/models/`) — le dialogue avec la base

Tous les modèles sont des **modules de fonctions** qui contiennent le SQL paramétré (`%s`).
Aucun modèle ne fait d'affichage.

### 6.1 `utilisateur.py` — comptes, rôles, sécurité, modération

| Fonction | Rôle |
|---|---|
| `trouver(id)` / `trouver_par_email(email)` / `email_existe()` | lectures |
| `creer_client(prenom, nom, email, mdp)` | transaction : `utilisateur` + `client` + trace CGU (`cgu_acceptee_at`, `cgu_version`) |
| `verifier_connexion(email, mdp)` | vérifie le hash bcrypt, compte les échecs, bloque 15 min après **5 échecs**, refuse si `statut_compte='suspendu'` |
| `definir_mot_secret(id, secret)` / `verifier_ancien_mot_secret(id, ancien)` | mot secret hashé, **3 tentatives** max au changement |
| `reinitialiser_par_mot_secret(email, secret, nouveau_mdp)` | `'ok' \| 'bloque' \| 'suspendu' \| 'echec'` |
| `maj_profil(id, data)` / `infos_reparateur(id)` / `devenir_reparateur(...)` / `maj_infos_reparateur(...)` | profil et entreprise |
| `roles_de(id)` | liste des rôles d'un compte |
| `tous_pour_moderation(role, recherche)` | liste filtrable par rôle et par nom/prénom/email, avec compteurs et statut |
| `suspendre(id)` / `reactiver(id)` / `supprimer(id)` | actions du modérateur (suppression en cascade) |

Exemple (transaction + hash bcrypt + preuve RGPD) :

```python
with db.transaction():
    hache = h.hash_password(mot_de_passe)
    uid = db.execute(
        """INSERT INTO utilisateur (prenom, nom, email, mot_de_passe,
                                    cgu_acceptee_at, cgu_version)
           VALUES (%s, %s, %s, %s, NOW(), %s)""",
        (prenom, nom, email, hache, config.CGU_VERSION),
    )
    db.execute("INSERT INTO client (id_utilisateur) VALUES (%s)", (uid,))
```

### 6.2 `service.py` — les prestations proposées

`tous_avec_reparateur()`, `pour_reparateur(id)`, `trouver(id)`, `trouver_avec_reparateur(id)`,
`stats_avis(id)` (moyenne sur les avis `statut = 'valide'`), `creer(...)`, `appartenant_a(id, rep_id)`,
`modifier(...)`, `supprimer(...)`, `mes_services(id)`, `tous_pour_moderation()`,
`supprimer_par_moderateur(id)`.

**Le modèle porte la sécurité** : `modifier()`, `supprimer()` et `appartenant_a()` ont tous
`AND reparateur_id = %s` dans le SQL. Un réparateur ne peut **jamais** modifier le service d'un
autre, même en forgeant l'URL.

### 6.3 `reservation.py` — le cœur métier

| Fonction | Rôle |
|---|---|
| `creer(client_id, service_id, adresse, date)` | statut initial `en_attente` |
| `mes_reservations(client_id)` | liste du client avec devis, paiement et avis liés (LEFT JOIN) |
| `appartenant_a_client(id, client_id, statut)` | contrôle de propriété |
| `modifier(id, client_id, adresse, date)` | **modifie l'adresse/date d'une demande `en_attente`** (2.1) |
| `annuler(id, client_id)` | `WHERE … client_id = %s AND statut = 'en_attente'` |
| `pouvoir_payer()` / `pouvoir_avis()` / `pouvoir_signalement()` | droits métier |
| `changer_statut(id, rep_id, statut)` | le réparateur agit **seulement** sur ses services |
| `en_attente()` / `a_venir()` / `historique()` | les 3 tableaux de l'espace réparateur |
| `stats_terminees()` / `stats_paiements()` / `nb_en_attente()` / `detail_gains()` | page « Mes gains » |

### 6.4 `devis.py` — les devis avant confirmation

`existe_pour_reservation()`, `creer(...)`, `trouver(id)`, `pour_reservation(res_id)`,
`repondre(devis_id, res_id, decision)` : le réparateur propose description, main-d'œuvre,
coût des pièces, délai et remarque ; le client **accepte** ou **refuse** ; la confirmation de la
réservation par le réparateur est bloquée tant que le devis attend une réponse.

### 6.5 `avis.py` — les avis clients et leur modération

`existe_pour_reservation()` (1 avis max), `creer()`, `en_attente()` (`moderateur_id IS NULL`),
`moderes()`, `publics_pour_service(id)`, `publics_pour_reparateur(id)` (uniquement
`statut = 'valide'`), `pour_reparateur(id)` (tous les avis reçus avec leur statut, pour « Mes avis »),
`valider(avis_id, mod_id)`, `masquer(avis_id, mod_id)`, `supprimer(avis_id)`.

> **Avis publics** : la fiche service, le profil public et la moyenne n'affichent que les avis
> `statut = 'valide'`. `masquer()` retire un avis abusif du public sans le détruire ; `valider()`
> le réhabilite.

### 6.6 `signalement.py` — les problèmes signalés

`creer()`, `tous_avec_infos()`, `dernier_apercu()` (5 derniers), `trouver_detail(id)`,
`changer_statut(id, statut, mod_id, reponse=None)` : enregistre `reponse` + `date_reponse`
quand le modérateur répond au client.

### 6.7 Les autres modèles

- `paiement.py` : `existe_pour_reservation()` (anti double paiement) et `creer(...)`. **Aucun
  numéro de carte ni donnée bancaire** n'est stockée.
- `reparateur.py` : `profil_public(id)` et `avec_coordonnees()` (base de la carte Leaflet).
- `auth_remember.py` : 4 fonctions du cookie mémorisé (voir §5.8).

---

## 7. Les contrôleurs (`code/controllers/`)

| Module | Fonctions principales |
|---|---|
| `base.py` | outils communs (`render`, `redirect`, `post`, `get_int`, `filtres`, `template_helpers`) |
| `auth.py` | `connexion`, `inscription` (CGU obligatoires), `deconnexion`, `mot_de_passe_oublie` (par mot secret), `creer_mot_secret` |
| `home.py` | `index` (services publics), `carte`, `dashboard`, `basculer_profil` |
| `page.py` | `cgu` (CGU / RGPD) |
| `profil.py` | `index` : 3 formulaires via champ caché `action` (`profil`, `devenir_reparateur` / `infos_reparateur`, `mot_secret`) |
| `service.py` | `show` (fiche publique + avis validés) |
| `reservation.py` | `nouvelle`, `mes_reservations`, **`modifier`**, `annuler` |
| `devis.py` | `nouveau`, `repondre` |
| `paiement.py` | `index` (simulation ou Stripe), `validation` (retour Stripe vérifié côté serveur) |
| `avis.py` | `index` (1 avis max sur réservation terminée) |
| `signalement.py` | `index` (visible par l'auteur ou un modérateur) |
| `reparateur.py` | `profil_public`, `accueil` (confirmer/annuler/terminer), `ajouter_service`, `mes_services`, `editer_service`, `mes_gains`, **`mes_avis`** |
| `moderateur.py` | `accueil`, **`utilisateurs`**, **`utilisateur_action`**, **`services`**, `signalements`, `signalement_detail` (avec réponse), `avis_moderation` (valider / masquer / supprimer) |

Le schéma est toujours le même : garde d'accès (`auth.require_*`), vérification de propriété dans
le modèle, traitement du POST, message flash et redirection (`c.redirect(...)`).

Exemple — action modérateur sur un compte :

```python
if cible_id == auth.id():                 # pas d'auto-suspension
    …
roles = utilisateur.roles_de(cible_id)
if "moderateur" in roles:                 # un modérateur ne suspend pas un modérateur
    …
if action == "suspendre":
    utilisateur.suspendre(cible_id)
elif action == "reactiver":
    utilisateur.reactiver(cible_id)
elif action == "supprimer":
    utilisateur.supprimer(cible_id)
return c.redirect("moderateurUtilisateurs")
```

---

## 8. Les vues (`code/templates/`) — Jinja2, sans SQL

### 8.1 L'organisation

`templates/layout/base.html` est le **gabarit commun** unique, rendu par `controllers.base.render()`.

**Il existe deux mises en page** (4ᵉ paramètre de `render()`) :

| `layout` | Rendu | Utilisé pour |
|---|---|---|
| `'header'` (défaut) | barre de navigation en haut + `<main class="container">` | pages publiques : accueil, carte, fiche service, profil public, CGU, connexion |
| `'sidebar'` | **menu latéral gauche** + top bar | tous les tableaux de bord : client, réparateur, modérateur |

`base.html` :

```jinja2
<body data-role="{{ profilActif or 'visiteur' }}">
    <header class="navbar">… navigation selon isLoggedIn() / mesRoles …</header>
    {% if flash %}<div class="alert alert-{{ flash.type }} flash-global">{{ flash.message }}</div>{% endif %}
    {% if not layoutSidebar %}
        <main class="container">
    {% else %}
        {% include 'layout/sidebar.html' %}
    {% endif %}
    {% include view_path %}
    {% if not layoutSidebar %}</main>{% else %}</main></div>{% endif %}
    {% include 'layout/footer.html' %}
```

**Le contenu de la sidebar dépend du profil actif** (`roleActif()`), et le CSS colore le dashboard
selon `body[data-role]` : client = bleu, réparateur = vert, modérateur = violet. Un compte multi-rôles
voit le bloc « Changer de profil » qui appelle `basculerProfil&role=…` → `auth.set_role_actif()`.

`base.html` n'applique pas la garde du mot secret : elle est centralisée dans
`controllers/base.py:render()` (sauf `creerMotSecret` et `deconnexion`), ce qui évite tout oubli
dans un contrôleur.

### 8.2 Le style d'une vue

```jinja2
<h1>{{ reservation.service_titre }}</h1>
{% if errors %}
    <div class="alert alert-error"><ul>{% for error in errors %}<li>{{ error }}</li>{% endfor %}</ul></div>
{% endif %}
{% for a in avis %}
    <div class="card avis-item"><strong>{{ a.note|etiles }}</strong> — {{ a.cli_prenom }}</div>
{% endfor %}
```

Règles des vues :
- **échappement automatique Jinja2** : `{{ … }}` échappe le HTML (anti-XSS) ; le filtre `nl2br`
  échappe d'abord avec `markupsafe.escape` avant d'insérer `<br>` ;
- les liens passent par `{{ url('route', {'id': …}) }}` ;
- les formulaires POST pointent explicitement vers `action="{{ url('maRoute') }}"` ;
- les images de service utilisent le chemin stocké en base (`assets/uploads/…`).

### 8.3 La vue `home/carte.html` : la seule vue avec du JavaScript

Elle reçoit `reparateurs_json` (sérialisé avec `json.dumps` sécurisé côté contrôleur) et initialise
Leaflet :

```javascript
const reparateurs = {{ reparateurs_json|safe }};
const carte = L.map('carte').setView([46.6, 2.4], 6);
L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {…}).addTo(carte);
```

Puis, pour chaque réparateur : **un cercle par service** (rayon d'action = `rayon × 1000` mètres)
et un marqueur avec une bulle (nom, ville, services, lien vers le profil public).
Leaflet est chargé par CDN (`unpkg.com`) — c'est la seule dépendance externe du projet.

---

## 9. La base de données (11 tables)

```
utilisateur (supertype : identité + sécurité + statut_compte)
   │  1,1
   ├── client      (rôle)                    ──┐
   ├── reparateur  (rôle + entreprise + lat/lng) ─┐
   └── moderateur  (rôle)                    ──┐  │
                                               │  │
service (reparateur_id) ───────────────────────┘  │
   │                                              │
   └── reservation (client_id, service_id) ───────┘
         ├── devis       (statut en_attente / accepte / refuse)
         ├── paiement    (reservation_id UNIQUE)
         ├── avis        (reservation_id UNIQUE, statut en_attente/valide/masque)
         └── signalement (reponse, date_reponse, moderateur_id)
auth_remember (user_id, token_hash, expires_at)
```

| Table | Contenu | Points importants |
|---|---|---|
| `utilisateur` | identité commune + mot de passe **bcrypt** + mot secret + `statut_compte` | compteurs anti force brute (`tentatives_connexion`, `blocage_jusqua`, `tentatives_secret`, `blocage_secret_jusqua`), `cgu_acceptee_at` / `cgu_version` (preuve RGPD) |
| `client` / `reparateur` / `moderateur` | **spécialisation** du rôle | `id_utilisateur` = PK = FK, `ON DELETE CASCADE` |
| `reparateur` | entreprise, SIRET, description, `latitude` / `longitude` DECIMAL(10,7) | la carte n'affiche que ceux qui ont des coordonnées |
| `service` | titre, description, tarif, rayon, image | FK `reparateur_id` |
| `reservation` | adresse, date, statut `ENUM('en_attente','confirmee','annulee','terminee')` | FK client + service |
| `devis` | `description_intervention`, `main_oeuvre`, `cout_pieces`, `delai_jours`, `remarque`, `statut` | 1 devis par réservation ; obligatoire avant confirmation |
| `paiement` | montant, moyen, statut | `reservation_id UNIQUE` → 1 paiement max |
| `avis` | note 1-5 + commentaire + `statut` | `reservation_id UNIQUE`, `CHECK (note BETWEEN 1 AND 5)`, `statut = 'valide'` = public |
| `signalement` | motif, description, statut, `reponse`, `date_reponse` | `moderateur_id NULL` = non traité |
| `auth_remember` | `token_hash` CHAR(64), `expires_at` | seul le SHA-256 du jeton est stocké |

**Le « modèle à spécialisation »** (supertype + sous-tables) est un modèle classique de MERISE :
les attributs communs sont factorisés dans `utilisateur`, chaque rôle a sa table. Cela évite de
répéter prénom/nom/email/mot de passe dans trois tables. Le « double rôle » est permis puisqu'un
utilisateur peut avoir une ligne dans `client` **et** dans `reparateur`.

---

## 10. La sécurité — les mesures en place

| Risque | Mesure | Où |
|---|---|---|
| **XSS** (script injecté) | échappement automatique Jinja2 + `markupsafe.escape` dans `nl2br` | `templates/` + `controllers/base.py` |
| **Injection SQL** | requêtes **paramétrées** (`%s` + tuple) partout | tous les modèles |
| **Mots de passe volés** | **bcrypt** (`$2b$`), compatible avec les hashes PHP `$2y$` | `core/helpers.py` |
| **Force brute** | 5 échecs de connexion → blocage 15 min | `models/utilisateur.py:verifier_connexion` |
| **Force brute (mot secret)** | 3 échecs → blocage 15 min (changement et récupération) | `models/utilisateur.py` |
| **Énumération de comptes** | message identique « Email ou mot secret incorrect » | `controllers/auth.py` |
| **Fichiers piégés** | `gerer_upload()` : extension **et** MIME **et** en-tête vérifié par **Pillow** **et** taille ≤ 2 Mo, nom regénéré (`srv_<hex>.jpg`) | `core/helpers.py` |
| **Fuite / dépendance** | contrôleurs protégés par `require_login/reparateur/moderateur` **et** propriétaire vérifié dans le SQL | contrôleurs + modèles |
| **Compte suspendu** | déconnecté en `before_request`, login/reset/cookie refusés | `app.py`, `core/auth.py`, `models/utilisateur.py` |
| **Vol de cookie** | `HttpOnly` + `SameSite=Lax` + `Secure` en HTTPS ; SHA-256 + rotation | `core/helpers.py`, `models/auth_remember.py` |
| **Données bancaires** | jamais stockées : Stripe Checkout ou simulation | `core/stripe_gateway.py` |

**Politique de mot de passe (CNIL/RGPD)** — `core/helpers.py:valider_mot_de_passe()` :
8 à 72 caractères (limite bcrypt), au moins une majuscule, une minuscule, un chiffre et un
caractère spécial ; des messages précis indiquent ce qui manque. Appliquée à l'inscription et aux
réinitialisations.

---

## 11. Les parcours complets, pas à pas

### 11.1 Inscription (client)

```
1. GET  ?route=inscription            → formulaire
2. POST ?route=inscription            → vérifications :
   ├ champs requis, format email
   ├ valider_mot_de_passe() (8–72, maj/min/chiffre/spécial)
   ├ confirmation identique
   ├ CGU acceptées (case obligatoire)  → sinon refus
   └ email déjà utilisé ?              → sinon refus
3. utilisateur.creer_client()         → transaction : utilisateur + client + trace CGU
4. auth.login()                       → session Flask créée
5. redirect('creerMotSecret')         → controllers/base.py:render() bloque toute autre
                                        route (sauf creerMotSecret / deconnexion)
```

### 11.2 Réservation → modification → devis → paiement → avis → signalement

```
Fiche service (?route=service&id=4) → « Réserver »
  → reservationNouvelle : adresse + date → statut 'en_attente'
  → reservationModifier (2.1) : le client modifie adresse/date tant que 'en_attente'
  → devis : le réparateur rédige description + main-d'œuvre + pièces + délai
  → devisRepondre : le client accepte ou refuse
  → reparateurAccueil : « Confirmer » (bloqué sans devis accepté), « Annuler », « Terminer »
  → paiement : simulation OU Stripe Checkout → paiementValidation (vérifié côté serveur)
  → le client : « Signaler » (problème) et/ou « Laisser un avis » (1 seul, si 'terminee')
  → le modérateur : valide / masque l'avis, traite le signalement avec une réponse
```

### 11.3 Espace réparateur

```
?route=reparateurAccueil
  ├ Demandes en attente  → Établir un devis / Confirmer / Annuler
  ├ RDVs à venir         → Marquer terminée / Annuler
  └ Historique           (terminées, annulées, RDVs passés)
?route=ajouterService   → titre, description, tarif, rayon, photo (upload)
?route=mesServices      → Modifier / Supprimer (+ fichier image)
?route=mesGains         → CA, encaissé, nb interventions, détail paiements
?route=mesAvis          → avis reçus + statut de modération
```

### 11.4 Espace modérateur

```
?route=moderateurAccueil      → compteurs + accès rapide
?route=moderateurUtilisateurs → recherche, filtre rôle, suspendre / réactiver / supprimer
?route=moderateurServices     → liste des services publiés, retrait d'un service
?route=signalements           → liste (indicateur « réponse »)
?route=signalementDetail&id=  → statut + réponse au client
?route=avisModeration         → valider / masquer / réhabiliter / supprimer
```

---

## 12. Le CSS (`code/static/css/style.css` — 691 lignes)

Le style est construit autour de **variables CSS** (le thème « vert écolo ») :

```css
:root {
    --vert-900: #14352a;   --vert-700: #256c50;   --vert-500: #34a56b;
    --vert-300: #74c69d;   --vert-100: #d8f3dc;   --vert-50:  #f1f8f0;
    --degrade: linear-gradient(135deg, #2f8f5b, #1c5c3a);
    --radius: 14px;  --ombre: 0 6px 24px rgba(20,53,42,.08);
}
```

Classes principales : `.navbar` (collante, verre dépoli), `.hero` (bandeau d'accueil),
`.eco-points`, `.engagement`, `.grid`/`.card`, `.btn` (+ `-secondaire`, `-danger`, `-small`),
`.form`, `.table`, `.badge` (+ variantes de statut), `.alert` (`-error`/`-success`/`-info`),
`.stat-card`, `.avis-item`, `.map`, `.footer`.

Le thème **moderne** vient de : coins arrondis, ombres douces, `hover` avec élévation
(`transform: translateY(-4px)`), dégradés, transitions, et un bloc `@media` pour le mobile.
`body[data-role]` applique les 3 couleurs de tableau de bord (client bleu, réparateur vert,
modérateur violet).

**Images** : `assets/img/hero-accueil.jpg` (cycliste), `velo-reparation.jpg` (atelier),
`velo-vert.jpg` (vélo de ville), `favicon.svg` (logo vélo). Les crédits photo (licences CC)
figurent dans le pied de page.

---

## 13. « Les 10 choses à retenir » pour la soutenance

1. **MVC** : contrôleur = logique, modèle = SQL, vue = Jinja2. Le dispatcher `app.py` route tout.
2. **URLs conservées** : `/index.php?route=…` fonctionne à l'identique malgré le passage à Flask.
3. **PyMySQL unique** : une seule connexion `core/db.py:get()`, requêtes toujours paramétrées.
4. **Jinja2** : échappement automatique (anti-XSS), gabarit `layout/base.html` + `sidebar`.
5. **bcrypt** : mots de passe et mot secret hashés, compatibles avec les hashes PHP `$2y$`.
6. **Rôles multiples** (client + réparateur) via 3 tables de spécialisation + bascule de profil.
7. **Garde-fous** : `require_*` dans les contrôleurs + propriétaire vérifié dans le SQL.
8. **Mot secret obligatoire** : centralisé dans `controllers/base.py:render()` + récupération du
   mot de passe avec 3 tentatives max.
9. **Modération complète** : comptes (suspendre/réactiver/supprimer), services, signalements avec
   réponse, avis (valider / masquer / réhabiliter).
10. **Paiement** : Stripe Checkout (mode test) si clé configurée, simulation sinon, et **jamais de
    données bancaires** dans la base.

---

## 14. Glossaire

| Terme | Signification |
|---|---|
| **MVC** | Modèle / Vue / Contrôleur |
| **Flask** | micro-framework Python : routing, session, `render_template`, cookies |
| **Dispatcher** | point d'entrée unique qui associe `?route=` à une fonction (`app.py`) |
| **Jinja2** | moteur de gabarits Python (échappement HTML automatique, filtres, `include`) |
| **PyMySQL** | pilote MySQL Python ; `DictCursor` renvoie des lignes sous forme de dicts |
| **Requête paramétrée** | SQL avec `%s` remplis par le pilote (sûre, contre l'injection) |
| **bcrypt** | fonction de hachage lente adaptative pour mots de passe |
| **Session Flask** | mémoire serveur liée au navigateur (cookie signé `app.secret_key`) |
| **Flash** | message affiché une seule fois après une redirection |
| **Garde d'accès** | fonction `require_*` qui redirige si l'utilisateur n'a pas le bon rôle |
| **Anti force brute** | blocage temporaire après plusieurs échecs |
| **Transaction** | suite d'opérations « tout ou rien » (`begin` / `commit` / `rollback`) |
| **FK / CASCADE** | clé étrangère ; la suppression du parent supprime les lignes filles |
| **ENUM** | colonne à valeurs autorisées |
| **Modèle à spécialisation** | une table « mère » (`utilisateur`) + une table par rôle |

---

## 15. Comment tester chaque fonctionnalité (chemin de démonstration)

1. **Accueil** : hero, points éco, section engagement, grille de services.
2. **Carte** : deux réparateurs (Paris, Lyon), un cercle par service, clic sur une bulle → profil public.
3. **S'inscrire** : essayer un mot de passe faible → message précis ; refuser les CGU → refus ;
   définir le mot secret obligatoire.
4. **Se connecter** : 5 mauvais essais → « Réessayez après HH:MM » ; cocher « se souvenir de moi ».
5. **Réserver** un service, puis **modifier** l'adresse/date, puis **payer** (mode simulation).
6. **Espace réparateur** : établir un devis, confirmer le RDV, le marquer terminé, ajouter un
   service avec photo, consulter les gains et « Mes avis ».
7. **Laisser un avis** + **signaler** un problème.
8. **Espace modérateur** : suspendre/réactiver un compte, retirer un service, répondre à un
   signalement, valider ou masquer un avis (il disparaît alors des pages publiques), le réhabiliter.
9. **Profil** : devenir réparateur, renseigner latitude/longitude → apparaît sur la carte.
10. **Vérification automatique** : `python tests/verifier.py` → 137 contrôles, 0 échec.

---

*Ce guide est un complément à `README.md` (présentation) et `CONTEXTE-PROJET.md` (état d'avancement et décisions).*
