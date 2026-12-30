"""Base des contrôleurs : accès aux paramètres, rendu des gabarits, redirections."""
import re
from datetime import datetime

from flask import g, render_template, request, session as flask_session
from markupsafe import Markup, escape

from core import auth, helpers as h
import config


def get(champ, defaut=""):
    return request.args.get(champ, defaut)


def post(champ, defaut=""):
    return request.form.get(champ, defaut)


def get_int(champ, defaut=0):
    try:
        return int(request.args.get(champ, defaut))
    except (TypeError, ValueError):
        return defaut


def param_int(champ, defaut=0):
    """Lit GET puis POST (composer avec (int)($_GET[...] ?? $_POST[...] ?? 0))."""
    valeur = request.args.get(champ)
    if valeur is None:
        valeur = request.form.get(champ)
    try:
        return int(valeur) if valeur is not None else defaut
    except (TypeError, ValueError):
        return defaut


def is_post():
    return request.method == "POST"


def flash(type_msg, message):
    h.set_flash(type_msg, message)


def redirect(route, params=None):
    return h.redirect(h.url(route, params))


def render(vue, donnees=None, titre_page="", layout="header"):
    """Équivalent de Controller::render() : garde mot secret + includes layout."""
    route_courante = g.get("current_route", "accueil")
    if (auth.check() and not auth.mot_secret_defini()
            and route_courante not in ("creerMotSecret", "deconnexion")):
        h.set_flash("error", "Pour sécuriser votre compte, définissez d'abord votre mot secret.")
        return redirect("creerMotSecret")

    contexte = dict(donnees or {})
    contexte["pageTitle"] = titre_page
    contexte["layoutSidebar"] = (layout == "sidebar")
    contexte["flash"] = h.pop_flash()
    contexte["view_path"] = vue + ".html"
    contexte["routeCourante"] = route_courante
    contexte["profilActif"] = auth.role_actif() if auth.check() else None
    contexte["mesRoles"] = auth.roles() if auth.check() else []
    contexte["moi"] = h.current_user() if auth.check() else None
    contexte["form_data"] = request.form
    contexte["session_data"] = flask_session
    contexte["annee"] = datetime.now().year
    return render_template("layout/base.html", **contexte)


def template_helpers():
    """Fonctions et constantes exposées à tous les gabarits Jinja2."""
    return {
        "url": h.url,
        "e": lambda s: "" if s is None else str(s),
        "isLoggedIn": h.is_logged_in,
        "currentUserId": h.current_user_id,
        "currentUser": h.current_user,
        "rolesUtilisateur": h.roles_utilisateur,
        "estClient": h.est_client,
        "estReparateur": h.est_reparateur,
        "estModerateur": h.est_moderateur,
        "currentUserRole": h.current_user_role,
        "motSecretDefini": h.mot_secret_defini,
        "roleActif": h.role_actif,
        "estRoleActif": h.est_role_actif,
        "basculerProfilUrl": h.basculer_profil_url,
        "libelleRole": h.libelle_role,
        "libelleRoleCourt": h.libelle_role_court,
        "CGU_VERSION": config.CGU_VERSION,
        "CGU_DATE": config.CGU_DATE,
    }


def _date_fr(valeur, format_sortie="%d/%m/%Y %H:%M"):
    if not valeur:
        return ""
    if isinstance(valeur, datetime):
        return valeur.strftime(format_sortie)
    try:
        return datetime.fromisoformat(str(valeur).strip().replace("Z", "")).strftime(format_sortie)
    except (ValueError, TypeError):
        return str(valeur)


def _euros(valeur, decimales=2):
    try:
        return f"{float(valeur):,.{decimales}f}"
    except (ValueError, TypeError):
        return "0" + ("," + "0" * decimales if decimales else "")


def _libelle_statut(statut):
    return str(statut or "").replace("_", " ").capitalize()


def filtres():
    """Filtres Jinja2 reproduisant les fonctions PHP des vues."""
    return {
        "date_fr": _date_fr,
        "date_fr_court": lambda v: _date_fr(v, "%d/%m/%Y"),
        "euros": _euros,
        "libelle_statut": _libelle_statut,
        "nl2br": lambda s: Markup(re.sub(r"\r\n|\r|\n", "<br>\n", str(escape(s or "")))),
        "etiles": lambda n: "⭐" * int(n or 0),
        "tronquer": lambda s, n=60: (str(s or "")[:n] + "…") if len(str(s or "")) > n else str(s or ""),
    }
