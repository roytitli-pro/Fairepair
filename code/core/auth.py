r"""Gestion de la session : connexion, rôles, garde-fous d'accès (équivalent de App\Core\Auth)."""
from flask import session

from core import db
from core import helpers as h
from models import auth_remember, utilisateur


def check():
    return "user_id" in session


def id():
    return session.get("user_id")


def login(user_id, prenom):
    session["user_id"] = int(user_id)
    session["prenom"] = prenom
    session["role"] = role()
    session["role_actif"] = role_par_defaut()


def logout():
    token = h.lire_cookie_memorise()
    if token is not None:
        auth_remember.supprimer(token)
        h.supprimer_cookie_memorise()
    session.clear()


def restore():
    """Reconstruit la session depuis le cookie « se souvenir de moi »."""
    if check():
        return
    token = h.lire_cookie_memorise()
    if token is None:
        return
    user_id = auth_remember.utilisateur_id_de(token)
    if user_id is None:
        h.supprimer_cookie_memorise()
        return
    user = utilisateur.trouver(user_id)
    if not user or user.get("statut_compte") == "suspendu":
        auth_remember.supprimer(token)
        h.supprimer_cookie_memorise()
        return
    # Rotation du jeton
    auth_remember.supprimer(token)
    h.definir_cookie_memorise(auth_remember.creer(user_id))
    login(user_id, user["prenom"])


def user():
    uid = id()
    return None if uid is None else utilisateur.trouver(uid)


def roles():
    uid = id()
    if uid is None:
        return []
    result = []
    for role_nom in ("client", "reparateur", "moderateur"):
        if db.one(f"SELECT 1 AS ok FROM {role_nom} WHERE id_utilisateur = %s", (uid,)):
            result.append(role_nom)
    return result


def is_client():
    return "client" in roles()


def is_reparateur():
    return "reparateur" in roles()


def is_moderateur():
    return "moderateur" in roles()


def role():
    r = roles()
    return r[0] if r else None


def compte_suspendu():
    """Vrai si l'utilisateur connecté a été suspendu par un modérateur."""
    u = user()
    return bool(u and u.get("statut_compte") == "suspendu")


def mot_secret_defini():
    uid = id()
    if uid is None:
        return False
    row = db.one("SELECT mot_secret FROM utilisateur WHERE id = %s", (uid,))
    return bool(row and row["mot_secret"] is not None)


def role_par_defaut():
    r = roles()
    for prefere in ("reparateur", "moderateur", "client"):
        if prefere in r:
            return prefere
    return r[0] if r else None


def role_actif():
    uid = id()
    if uid is None:
        return None
    actif = session.get("role_actif")
    if actif is not None and actif in roles():
        return actif
    return role_par_defaut()


def set_role_actif(r):
    if r in roles():
        session["role_actif"] = r
        session["role"] = r


def est_role_actif(r):
    return role_actif() == r


LIBELLES = {
    "client": "Espace client",
    "reparateur": "Espace réparateur",
    "moderateur": "Espace modération",
}
LIBELLES_COURTS = {
    "client": "Client",
    "reparateur": "Réparateur",
    "moderateur": "Modérateur",
}


def libelle_role(r):
    return LIBELLES.get(r, r.capitalize() if r else "")


def libelle_role_court(r):
    return LIBELLES_COURTS.get(r, r.capitalize() if r else "")


def _require_login_result():
    if not check():
        return h.redirect(h.url("connexion"))
    return None


def require_login():
    return _require_login_result()


def require_reparateur():
    redir = _require_login_result()
    if redir:
        return redir
    if not is_reparateur():
        h.set_flash("error", "Cette page est réservée aux réparateurs.")
        return h.redirect(h.url("accueil"))
    return None


def require_moderateur():
    redir = _require_login_result()
    if redir:
        return redir
    if not is_moderateur():
        h.set_flash("error", "Cette page est réservée aux modérateurs.")
        return h.redirect(h.url("accueil"))
    return None
