"""Fonctions utilitaires (équivalent de app/Core/helpers.php)."""
import hashlib
import os
import re
import secrets
import urllib.parse
from datetime import datetime, timezone

from flask import abort, g, redirect as flask_redirect, request, session, url_for

import config
from core import auth, db

# ============================================================
#  URLs : on conserve exactement les URLs PHP (index.php?route=…)
# ============================================================
def url(route, params=None):
    """Construit une URL interne : index.php?route=monRoute&param=valeur."""
    p = {"route": route}
    if params:
        p.update(params)
    return "index.php?" + urllib.parse.urlencode(p)


def absolute_url(chemin):
    """Transforme un chemin relatif en URL absolue (requis par Stripe)."""
    return request.host_url.rstrip("/") + "/" + chemin.lstrip("/")


def redirect(chemin):
    """Redirige (équivalent de header('Location: …'); exit)."""
    return flask_redirect(chemin, code=302)


# ============================================================
#  Messages flash (affichés une seule fois puis effacés)
# ============================================================
def set_flash(type_msg, message):
    session["flash"] = {"type": type_msg, "message": message}


def pop_flash():
    return session.pop("flash", None)


# ============================================================
#  « Se souvenir de moi » : cookie 30 jours, jeton hexadécimal 64
# ============================================================
def definir_cookie_memorise(valeur, response=None):
    """Pose le cookie sur la réponse (ou via g après le rendu)."""
    if response is not None:
        response.set_cookie(
            config.COOKIE_MEMORISE,
            valeur,
            max_age=30 * 86400,
            path="/",
            httponly=True,
            samesite="Lax",
            secure=request.is_secure,
        )
    else:
        g.setdefault("cookies_to_set", []).append((config.COOKIE_MEMORISE, valeur, 30 * 86400))
    return response


def supprimer_cookie_memorise(response=None):
    if response is not None:
        response.delete_cookie(config.COOKIE_MEMORISE, path="/", httponly=True, samesite="Lax")
    else:
        g.setdefault("cookies_to_delete", []).append(config.COOKIE_MEMORISE)
    return response


def lire_cookie_memorise():
    valeur = request.cookies.get(config.COOKIE_MEMORISE)
    return valeur if valeur and re.fullmatch(r"[a-f0-9]{64}", valeur) else None


def apply_cookies(response):
    """Applique les cookies demandés pendant le traitement de la requête."""
    for nom, valeur, max_age in g.get("cookies_to_set", []):
        response.set_cookie(
            nom, valeur, max_age=max_age, path="/", httponly=True,
            samesite="Lax", secure=request.is_secure,
        )
    for nom in g.get("cookies_to_delete", []):
        response.delete_cookie(nom, path="/", httponly=True, samesite="Lax")
    return response


# ============================================================
#  Raccourcis d'authentification → délèguent à core.auth
# ============================================================
def is_logged_in():
    return auth.check()


def current_user_id():
    return auth.id()


def current_user():
    if "current_user_cache" not in g:
        g.current_user_cache = auth.user()
    return g.current_user_cache


def roles_utilisateur():
    return auth.roles()


def est_client():
    return auth.is_client()


def est_reparateur():
    return auth.is_reparateur()


def est_moderateur():
    return auth.is_moderateur()


def current_user_role():
    return auth.role()


def mot_secret_defini():
    return auth.mot_secret_defini()


def role_actif():
    return auth.role_actif()


def est_role_actif(role):
    return auth.est_role_actif(role)


def basculer_profil_url(role):
    return url("basculerProfil", {"role": role})


def libelle_role(role):
    return auth.libelle_role(role)


def libelle_role_court(role):
    return auth.libelle_role_court(role)


# ============================================================
#  Upload d'image (services) : type MIME réel, taille 2 Mo
#  Retourne 'assets/uploads/…' ou None (+ messages dans errors)
# ============================================================
UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "..", "static", "uploads")
EXTENSIONS_MIME = {
    "jpg": "image/jpeg", "jpeg": "image/jpeg",
    "png": "image/png", "webp": "image/webp", "gif": "image/gif",
}


def gerer_upload(champ, errors):
    fichier = request.files.get(champ)
    if not fichier or not fichier.filename:
        return None

    ext = fichier.filename.rsplit(".", 1)[-1].lower() if "." in fichier.filename else ""
    if ext not in EXTENSIONS_MIME or (fichier.mimetype or "") != EXTENSIONS_MIME[ext]:
        errors.append("L'image doit être un fichier JPG, PNG, WebP ou GIF.")
        return None

    contenu = fichier.read(2 * 1024 * 1024 + 1)
    if len(contenu) > 2 * 1024 * 1024:
        errors.append("L'image est trop lourde (2 Mo maximum).")
        return None

    # Vérifie l'en-tête réel du fichier (équivalent de getimagesize)
    from PIL import Image
    import io
    try:
        with Image.open(io.BytesIO(contenu)) as img:
            img.verify()
    except Exception:
        errors.append("Le fichier envoyé n'est pas une image valide.")
        return None

    dossier = os.path.abspath(UPLOAD_DIR)
    os.makedirs(dossier, exist_ok=True)
    nom = "srv_" + secrets.token_hex(8) + "." + ext
    with open(os.path.join(dossier, nom), "wb") as f:
        f.write(contenu)
    return "assets/uploads/" + nom


def supprimer_fichier_upload(chemin_relatif):
    """Supprime une image uploadée, uniquement dans static/uploads."""
    if not chemin_relatif:
        return
    base = os.path.abspath(UPLOAD_DIR)
    chemin = os.path.abspath(os.path.join(base, "..", chemin_relatif))
    if chemin.startswith(base + os.sep) and os.path.isfile(chemin):
        try:
            os.remove(chemin)
        except OSError:
            pass


# ============================================================
#  Politique de mot de passe (CNIL / RGPD)
#  Retourne la liste des non-conformités ; vide = valide.
# ============================================================
def valider_mot_de_passe(mdp):
    erreurs = []
    if len(mdp) < 8:
        erreurs.append("Le mot de passe doit contenir au moins 8 caractères.")
    if len(mdp) > 72:
        erreurs.append("Le mot de passe ne doit pas dépasser 72 caractères (limite bcrypt).")
    if not re.search(r"[A-Z]", mdp):
        erreurs.append("Le mot de passe doit contenir au moins une majuscule.")
    if not re.search(r"[a-z]", mdp):
        erreurs.append("Le mot de passe doit contenir au moins une minuscule.")
    if not re.search(r"[0-9]", mdp):
        erreurs.append("Le mot de passe doit contenir au moins un chiffre.")
    if not re.search(r"[^A-Za-z0-9]", mdp):
        erreurs.append("Le mot de passe doit contenir au moins un caractère spécial (ex. ! @ # $ %).")
    return erreurs


def hash_password(mdp):
    """Hash bcrypt compatible avec password_hash() / password_verify() de PHP."""
    import bcrypt
    return bcrypt.hashpw(mdp.encode("utf-8"), bcrypt.gensalt()).decode("ascii")


def verify_password(mdp, hache):
    """Vérifie un hash bcrypt $2y$ (PHP) ou $2b$ (Python)."""
    import bcrypt
    if not hache:
        return False
    h = hache
    if h.startswith("$2y$"):
        h = "$2b$" + h[4:]
    try:
        return bcrypt.checkpw(mdp.encode("utf-8"), h.encode("ascii"))
    except (ValueError, TypeError):
        return False


def hash_secret(reponse):
    """Empreinte SHA-256 de la réponse au mot secret (comme en PHP)."""
    return hashlib.sha256(reponse.strip().lower().encode("utf-8")).hexdigest()
