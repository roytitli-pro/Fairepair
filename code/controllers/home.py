"""Accueil, carte géographique, tableau de bord et bascule de profil."""
from flask import request

from core import auth
from models import reparateur, service
from controllers import base as c

_ACCUEILS = {
    "client": "mesReservations",
    "reparateur": "reparateurAccueil",
    "moderateur": "moderateurAccueil",
}


def index():
    return c.render("home/index", {"services": service.tous_avec_reparateur()}, "Services disponibles")


def carte():
    reparateurs = reparateur.avec_coordonnees()
    par_reparateur = {}
    for srv in service.tous_avec_reparateur():
        par_reparateur.setdefault(int(srv["reparateur_id"]), []).append(srv)
    for rep in reparateurs:
        rep["services"] = par_reparateur.get(int(rep["id_utilisateur"]), [])
    return c.render("home/carte", {"reparateurs": reparateurs}, "Carte des réparateurs")


def dashboard():
    redir = auth.require_login()
    if redir:
        return redir
    return c.redirect(_ACCUEILS.get(str(auth.role_actif() or ""), "accueil"))


def basculer_profil():
    redir = auth.require_login()
    if redir:
        return redir
    role_demande = request.args.get("role", "")
    if role_demande not in auth.roles():
        c.flash("error", "Impossible de changer de profil.")
        return c.redirect("dashboard")
    auth.set_role_actif(role_demande)
    c.flash("success", "Profil actif : " + auth.libelle_role(role_demande) + ".")
    return c.redirect(_ACCUEILS.get(role_demande, "accueil"))
